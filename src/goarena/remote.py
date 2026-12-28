"""Run a bot in its own process, so a hang or crash only loses its game."""

import contextlib
import os
import queue
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from goarena.agents import Agent, BotLoadError, Resign
from goarena.engine import GameState
from goarena.match import BotFailure
from goarena.protocol import decode, encode

STARTUP_LIMIT = 30.0
# Allowance for the pipe on top of the move limit; the runner still enforces the limit itself.
GRACE = 0.5
LOG_BYTES = 64_000
MAX_REPLY = 10_000


def write_log(game: Path, **outputs: str) -> None:
    """Save what the bots printed beside the game, if they printed anything."""
    text = "".join(f"--- {color}\n{output}\n" for color, output in outputs.items() if output)
    if text:
        game.with_suffix(".log").write_text(text, encoding="utf-8")


class RemoteAgent(Agent):
    """An Agent that forwards to a worker process. Close it after the game."""

    def __init__(self, path: str | Path, startup_limit: float = STARTUP_LIMIT):
        self._limit = startup_limit
        self._seed = None
        self._known_moves = 0
        self._log = tempfile.TemporaryFile()  # noqa: SIM115 - closed in close()
        self._replies: queue.Queue = queue.Queue()
        self._process = subprocess.Popen(
            [sys.executable, "-m", "goarena.worker", str(path)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self._log,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        )
        threading.Thread(target=self._read, daemon=True).start()
        try:
            hello = self._receive(startup_limit)
            self.name, self.version = hello["name"], hello["version"]
        except (BotFailure, KeyError) as error:
            self.close()
            raise BotLoadError(f"{Path(path).name}: {error}") from error

    def _read(self) -> None:
        with contextlib.suppress(OSError, ValueError):
            while line := self._process.stdout.readline(MAX_REPLY):
                self._replies.put(line)
        self._replies.put(None)

    def _receive(self, limit: float | None) -> dict:
        try:
            line = self._replies.get(timeout=limit)
        except queue.Empty:
            self._kill()
            raise BotFailure("timeout", f"no reply within {limit:g}s") from None
        if line is None:
            self._replies.put(None)
            code = self._process.wait()
            raise BotFailure("crash", f"bot process exited with code {code}")
        try:
            reply = decode(line)
        except ValueError:
            self._kill()
            raise BotFailure("bad_output", f"unreadable reply: {line[:100]!r}") from None
        if "error" in reply:
            raise BotFailure("crash", str(reply["error"]))
        return reply

    def _request(self, message: dict, limit: float | None) -> dict:
        try:
            self._process.stdin.write(encode(message))
            self._process.stdin.flush()
        except (OSError, ValueError):
            raise BotFailure("crash", "bot process is gone") from None
        return self._receive(limit)

    def set_seed(self, seed: int) -> None:
        self._seed = seed

    def reset(self, board_size: int, color: int, komi: float) -> None:
        self._known_moves = 0
        message = {"type": "reset", "size": board_size, "color": color, "komi": komi}
        self._request(message | {"seed": self._seed}, self._limit)

    def select_move(self, state: GameState, time_limit: float | None = None) -> int:
        unseen = state.move_count - self._known_moves
        if unseen > 1:
            raise RuntimeError("RemoteAgent must be asked for every one of its turns")
        moves = [state.last_move] if unseen else []
        limit = None if time_limit is None else time_limit + GRACE
        reply = self._request({"type": "move", "moves": moves, "time_limit": time_limit}, limit)
        if reply.get("resign"):
            raise Resign
        move = reply.get("move")
        if type(move) is not int:
            raise BotFailure("bad_output", f"not a move: {str(reply)[:100]}")
        self._known_moves = state.move_count + 1
        return move

    def _kill(self) -> None:
        # The whole process group, so helpers the bot started go too.
        with contextlib.suppress(ProcessLookupError, PermissionError):
            if hasattr(os, "killpg"):
                os.killpg(self._process.pid, signal.SIGKILL)
            else:
                self._process.kill()

    def close(self) -> str:
        """Stop the worker and return the tail of what the bot wrote to stdout and stderr."""
        if self._log.closed:
            return ""
        self._kill()
        self._process.wait()
        with contextlib.suppress(OSError):
            self._process.stdin.close()
        size = self._log.seek(0, os.SEEK_END)
        self._log.seek(max(size - LOG_BYTES, 0))
        output = self._log.read().decode("utf-8", errors="replace")
        self._log.close()
        return output
