"""Reference agents."""

from random import Random

from goarena.engine import EMPTY, GameState, _board_tables


class RandomAgent:
    """Plays a random legal move, never fills its own eye, and passes when nothing else is left."""

    name = "random"

    def __init__(self, seed: int | None = None):
        self._random = Random(seed)

    def select_move(self, state: GameState) -> int:
        neighbors, _ = _board_tables(state.size)
        position = state.board.ravel()
        moves = [
            move
            for move in state.legal_moves()
            if move == state.pass_move
            or position[move] != EMPTY
            or any(position[adjacent] != state.to_move for adjacent in neighbors[move])
        ]
        points = [move for move in moves if move != state.pass_move]
        return self._random.choice(points) if points else state.pass_move
