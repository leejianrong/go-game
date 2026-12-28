"""Alpha-beta search with a simple area evaluation, meant for small boards."""

import time

from goarena.agents import Agent, sensible_moves
from goarena.engine import BLACK, GameState

WIN = 10_000.0


class _OutOfTime(Exception):
    pass


def _evaluate(state: GameState) -> float:
    """Value for the player to move: the result if the game is over, else stones and territory."""
    score = state.score()
    lead = score.black - score.white
    if state.to_move != BLACK:
        lead = -lead
    if state.is_over:
        return WIN + lead if lead > 0 else -WIN + lead
    mine = int((state.board == state.to_move).sum())
    theirs = int((state.board == 3 - state.to_move).sum())
    # Stones count most: early on, "area" credits a lone stone with the whole board.
    return 4 * (mine - theirs) + 0.1 * lead


def _moves(state: GameState) -> list[int]:
    moves = sensible_moves(state)
    # Pass only to answer a pass or when nothing else is left, to avoid aimless passing.
    if state.consecutive_passes or not moves:
        moves.append(state.pass_move)
    return moves


class MinimaxAgent(Agent):
    name = "minimax"

    def __init__(self, depth: int = 3, max_time: float = 2.0):
        self.depth = depth
        self.max_time = max_time

    def select_move(self, state: GameState, time_limit: float | None = None) -> int:
        budget = self.max_time if time_limit is None else min(self.max_time, time_limit * 0.9)
        self._deadline = time.monotonic() + budget
        center = (state.size - 1) / 2
        # Central moves first: better pruning, and the tie-break when nothing differs.
        moves = sorted(
            _moves(state),
            key=lambda m: abs(m // state.size - center) + abs(m % state.size - center),
        )
        best = moves[0]
        try:
            for depth in range(1, self.depth + 1):
                alpha = -float("inf")
                for move in moves:
                    value = -self._search(state.play(move), depth - 1, -float("inf"), -alpha)
                    if value > alpha:
                        alpha, leader = value, move
                best = leader
                moves.sort(key=lambda m: m != best)
        except _OutOfTime:
            pass
        return best

    def _search(self, state: GameState, depth: int, alpha: float, beta: float) -> float:
        if time.monotonic() > self._deadline:
            raise _OutOfTime
        if depth == 0 or state.is_over:
            return _evaluate(state)
        for move in _moves(state):
            alpha = max(alpha, -self._search(state.play(move), depth - 1, -beta, -alpha))
            if alpha >= beta:
                break
        return alpha
