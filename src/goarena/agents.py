"""The bot interface, the bot file loader and the random reference bot."""

import importlib.util
import random
import sys
from pathlib import Path

from goarena.engine import GameState, _board_tables

API_VERSION = 1


class Resign(Exception):
    """Raised from select_move to give up the game."""


class BotLoadError(Exception):
    """A bot file cannot be loaded or does not satisfy the Agent interface."""


class Agent:
    """Base class for bots. A bot file exposes make_agent() returning one of these."""

    name = "unnamed"
    version = "0"
    API_VERSION = API_VERSION

    def reset(self, board_size: int, color: int, komi: float) -> None:
        """Called before each game."""

    def select_move(self, state: GameState, time_limit: float | None = None) -> int:
        """Return a point as row*size+col, or state.pass_move, within time_limit seconds."""
        raise NotImplementedError


def check_agent(agent: object) -> None:
    version = getattr(agent, "API_VERSION", None)
    if version != API_VERSION:
        raise BotLoadError(f"API_VERSION is {version!r}, this goarena needs {API_VERSION}")
    for method in ("reset", "select_move"):
        if not callable(getattr(agent, method, None)):
            raise BotLoadError(f"agent has no {method}() method")


def load_agent(path: str | Path) -> Agent:
    """Import a bot file and return make_agent(). The file is trusted code."""
    path = Path(path).resolve()
    # A unique module name per load, so two bots called bot.py do not collide.
    name = f"goarena_bot_{path.stem}_{abs(hash(str(path)))}"
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise BotLoadError(f"{path}: not a Python file")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        factory = getattr(module, "make_agent", None)
        if not callable(factory):
            raise BotLoadError("no make_agent() function")
        agent = factory()
        check_agent(agent)
    except Exception as error:
        raise BotLoadError(f"{path.name}: {error}") from error
    return agent


def sensible_moves(state: GameState) -> list[int]:
    """Legal points that do not fill the mover's own eye. Never includes pass."""
    neighbors, _ = _board_tables(state.size)
    position = state.board.ravel()
    return [
        move
        for move in state.legal_moves()
        if move != state.pass_move
        and any(position[adjacent] != state.to_move for adjacent in neighbors[move])
    ]


class RandomAgent(Agent):
    """Plays a random legal move, never fills its own eye, and passes when nothing else is left."""

    name = "random"

    def __init__(self, seed: int | None = None):
        self._seed = seed
        self._random = random.Random(seed)

    def reset(self, board_size: int, color: int, komi: float) -> None:
        # Unseeded bots draw from the global generator, which the match runner seeds.
        if self._seed is None:
            self._random = random.Random(random.getrandbits(64))

    def select_move(self, state: GameState, time_limit: float | None = None) -> int:
        moves = sensible_moves(state)
        return self._random.choice(moves) if moves else state.pass_move
