"""Host one bot and answer the match runner: python -m goarena.worker bot.py.

Requests arrive on stdin and replies leave on the original stdout. Anything the bot itself
prints is sent to stderr, so it cannot corrupt the replies.
"""

import os
import sys
import threading
import time
import traceback

from goarena.agents import Resign, load_agent
from goarena.engine import GameState, Rules
from goarena.protocol import decode, encode, seed_bot

# Error text is cut so that a reply always fits the runner's line limit.
MAX_ERROR = 2_000


def _exit_with_runner(runner: int) -> None:
    """A killed or interrupted runner cannot clean up, so a busy bot has to notice by itself."""
    while os.getppid() == runner:
        time.sleep(0.5)
    os._exit(1)


def main() -> int:
    threading.Thread(target=_exit_with_runner, args=(os.getppid(),), daemon=True).start()
    requests = os.fdopen(os.dup(0), encoding="utf-8")
    replies = os.fdopen(os.dup(1), "w", encoding="utf-8")
    with open(os.devnull) as devnull:
        os.dup2(devnull.fileno(), 0)
    os.dup2(2, 1)
    sys.stdout = sys.stderr

    def reply(message: dict) -> None:
        replies.write(encode(message))
        replies.flush()

    try:
        agent = load_agent(sys.argv[1])
    except Exception as error:  # noqa: BLE001 - reported to the runner
        traceback.print_exc()
        reply({"error": str(error)[:MAX_ERROR]})
        return 1
    reply({"name": str(agent.name), "version": str(agent.version)})

    state = None
    for line in requests:
        request = decode(line)
        try:
            if request["type"] == "reset":
                state = GameState(size=request["size"], rules=Rules(komi=request["komi"]))
                if request["seed"] is not None:
                    seed_bot(request["seed"])
                agent.reset(request["size"], request["color"], request["komi"])
                reply({"ok": True})
                continue
            for move in request["moves"]:
                state = state.play(move)
            try:
                move = agent.select_move(state, request["time_limit"])
            except Resign:
                reply({"resign": True})
                continue
            if not hasattr(move, "__index__"):
                reply({"bad": repr(move)[:200]})
                continue
            move = move.__index__()
            reply({"move": move})
            # An illegal move ends the game in the runner, so there is nothing left to track.
            state = state.play(move)
        except Exception as error:  # noqa: BLE001 - reported to the runner
            traceback.print_exc()
            reply({"error": f"{type(error).__name__}: {error}"[:MAX_ERROR]})
    return 0


if __name__ == "__main__":
    sys.exit(main())
