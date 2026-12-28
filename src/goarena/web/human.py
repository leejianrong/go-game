"""The browser player, as an Agent that waits for a click."""

import queue

from goarena.agents import Agent, Resign
from goarena.engine import GameState
from goarena.match import BotFailure


class HumanAgent(Agent):
    name = "You"
    timed = False

    def __init__(self, timeout: float | None = 1800):
        self._timeout = timeout
        self._moves: queue.Queue = queue.Queue()
        self.state: GameState | None = None
        """The position awaiting a move, or None when it is not the player's turn."""

    def submit(self, move: int) -> None:
        """Queue a move. Raises IllegalMove, and changes nothing, if it cannot be played now."""
        state = self.state
        if state is None:
            raise ValueError("It is not your turn")
        state.play(move)
        self.state = None
        self._moves.put(move)

    def resign(self) -> None:
        self._moves.put(Resign())

    def select_move(self, state: GameState, time_limit: float | None = None) -> int:
        self.state = state
        try:
            move = self._moves.get(timeout=self._timeout)
        except queue.Empty:
            raise BotFailure("timeout", "no move was made in time") from None
        finally:
            self.state = None
        if isinstance(move, Resign):
            raise move
        return move
