"""Play one game between two agents."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from goarena.agents import Agent, Resign
from goarena.engine import BLACK, WHITE, GameState, IllegalMove, Rules
from goarena.protocol import seed_bot
from goarena.sgf import write_sgf

COLORS = {BLACK: "black", WHITE: "white"}
# SGF result suffix for a game that did not end on the board.
_SGF_REASON = {"resign": "R", "timeout": "T"}


class BotFailure(Exception):
    """A bot failed in a way that loses the game. reason is recorded in the result."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(detail or reason)
        self.reason = reason


@dataclass(frozen=True)
class Result:
    black: str
    white: str
    winner: str
    reason: str  # score, move_limit, resign, illegal_move, timeout, crash or bad_output
    black_score: float | None
    white_score: float | None
    moves: tuple[int, ...]
    size: int
    komi: float
    detail: str = ""

    def as_dict(self) -> dict:
        score = None
        if self.black_score is not None:
            score = {"black": self.black_score, "white": self.white_score}
        return {
            "black": self.black,
            "white": self.white,
            "winner": self.winner,
            "reason": self.reason,
            "score": score,
            "moves": len(self.moves),
            "size": self.size,
            "komi": self.komi,
            "detail": self.detail,
        }

    def sgf(self) -> str:
        letter = self.winner[0].upper()
        if self.black_score is not None:
            margin = abs(self.black_score - self.white_score)
            result = f"{letter}+{margin:g}" if margin else "0"
        else:
            result = f"{letter}+{_SGF_REASON.get(self.reason, 'F')}"
        comment = f"{self.reason}: {self.detail}" if self.detail else self.reason
        return write_sgf(
            self.moves,
            size=self.size,
            komi=self.komi,
            black=self.black,
            white=self.white,
            result=result,
            comment=comment,
        )


def play_match(
    black: Agent,
    white: Agent,
    *,
    size: int = 9,
    komi: float = 7.5,
    time_limit: float | None = None,
    seed: int | None = None,
    on_move: Callable[[GameState], None] | None = None,
) -> Result:
    """Run a game through GameState.play. A bot that misbehaves loses; this never raises for it."""
    state = GameState(size=size, rules=Rules(komi=komi))
    agents = {BLACK: black, WHITE: white}
    moves: list[int] = []

    def result(winner: int, reason: str, detail: str = "", scored: bool = False) -> Result:
        score = state.score() if scored else None
        return Result(
            black=black.name,
            white=white.name,
            winner=COLORS[winner],
            reason=reason,
            black_score=score.black if score else None,
            white_score=score.white if score else None,
            moves=tuple(moves),
            size=size,
            komi=komi,
            detail=detail,
        )

    def forfeit(loser: int, error: Exception) -> Result:
        if isinstance(error, Resign):
            reason, detail = "resign", ""
        elif isinstance(error, IllegalMove):
            reason, detail = "illegal_move", str(error)
        elif isinstance(error, BotFailure):
            reason, detail = error.reason, str(error)
        else:
            reason, detail = "crash", f"{type(error).__name__}: {error}"
        return result(BLACK + WHITE - loser, reason, detail)

    for color, agent in agents.items():
        try:
            if seed is not None:
                # One seed per colour, so a bot draws the same numbers in its own process.
                bot_seed = seed * 2 + color
                seed_bot(bot_seed)
                if hasattr(agent, "set_seed"):
                    agent.set_seed(bot_seed)
            agent.reset(size, color, komi)
        except Exception as error:  # noqa: BLE001 - any bot error loses the game
            return forfeit(color, error)

    while not state.is_over:
        color = state.to_move
        try:
            started = time.monotonic()
            move = agents[color].select_move(state, time_limit)
            elapsed = time.monotonic() - started
            timed = time_limit is not None and getattr(agents[color], "timed", True)
            if timed and elapsed > time_limit:
                raise BotFailure("timeout", f"took {elapsed:.2f}s, limit {time_limit:g}s")
            state = state.play(move)
        except Exception as error:  # noqa: BLE001 - any bot error loses the game
            return forfeit(color, error)
        moves.append(int(move))
        if on_move:
            on_move(state)

    score = state.score()
    # A custom integer komi can tie; white wins ties so there is always a winner.
    reason = "score" if state.consecutive_passes >= 2 else "move_limit"
    return result(score.winner or WHITE, reason, scored=True)


def save_sgf(result: Result, folder: Path, stem: str) -> Path:
    """Write the game to the next free <stem>-<n>.sgf in folder."""
    folder.mkdir(parents=True, exist_ok=True)
    number = 1
    while True:
        path = folder / f"{stem}-{number}.sgf"
        try:
            with path.open("x", encoding="utf-8") as file:
                file.write(result.sgf())
            return path
        except FileExistsError:
            number += 1
