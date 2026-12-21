"""Go move legality and Chinese area scoring."""

from dataclasses import dataclass, field, replace
from functools import cache
from operator import index
from random import Random
from typing import NamedTuple

import numpy as np

EMPTY, BLACK, WHITE = 0, 1, 2


class IllegalMove(ValueError):
    """A move cannot be played from the current position."""


@dataclass(frozen=True)
class Rules:
    komi: float = 7.5

    def move_limit(self, size: int) -> int:
        return 4 * size * size


class Score(NamedTuple):
    black: int
    white: float

    @property
    def winner(self) -> int | None:
        if self.black == self.white:
            return None
        return BLACK if self.black > self.white else WHITE


@cache
def _board_tables(size: int) -> tuple[tuple[tuple[int, ...], ...], tuple[tuple[int, int], ...]]:
    neighbors = []
    random = Random(size)
    stones = []
    for point in range(size * size):
        row, col = divmod(point, size)
        neighbors.append(
            tuple(
                neighbor
                for neighbor, on_board in (
                    (point - size, row > 0),
                    (point + size, row < size - 1),
                    (point - 1, col > 0),
                    (point + 1, col < size - 1),
                )
                if on_board
            )
        )
        stones.append((random.getrandbits(64), random.getrandbits(64)))
    return tuple(neighbors), tuple(stones)


def _chain_without_liberties(
    board: bytearray, point: int, neighbors: tuple[tuple[int, ...], ...]
) -> set[int] | None:
    """Return the whole chain if it has no liberties."""
    color = board[point]
    chain = {point}
    pending = [point]
    while pending:
        for adjacent in neighbors[pending.pop()]:
            if board[adjacent] == EMPTY:
                return None
            if board[adjacent] == color and adjacent not in chain:
                chain.add(adjacent)
                pending.append(adjacent)
    return chain


@dataclass(frozen=True)
class GameState:
    """A position on a 5–19 board. Points are row-major, with pass at size squared."""

    size: int = 9
    rules: Rules = field(default_factory=Rules)
    to_move: int = BLACK
    move_count: int = 0
    consecutive_passes: int = 0
    last_move: int | None = None
    position_hash: int = 0
    _position: bytes = field(default=b"", repr=False)
    # Store the board alongside its hash so a collision cannot make a move illegal.
    _history: frozenset[tuple[int, bytes]] = field(default_factory=frozenset, repr=False)

    def __post_init__(self) -> None:
        if not 5 <= self.size <= 19:
            raise ValueError("Board size must be between 5 and 19")
        if not self._position:
            position = bytes(self.pass_move)
            object.__setattr__(self, "_position", position)
            object.__setattr__(self, "_history", frozenset({(0, position)}))

    @property
    def board(self) -> np.ndarray:
        """Read-only int8 board indexed by row and column."""
        return np.frombuffer(self._position, dtype=np.int8).reshape(self.size, self.size)

    @property
    def pass_move(self) -> int:
        return self.size * self.size

    @property
    def is_over(self) -> bool:
        return self.consecutive_passes >= 2 or self.move_count >= self.rules.move_limit(self.size)

    def _play_point(self, move: int) -> tuple[int, bytes]:
        if self._position[move] != EMPTY:
            raise IllegalMove("Point is occupied")

        neighbors, stones = _board_tables(self.size)
        color = self.to_move
        opponent = BLACK + WHITE - color
        board = bytearray(self._position)
        board[move] = color
        position_hash = self.position_hash ^ stones[move][color - 1]
        for adjacent in neighbors[move]:
            if board[adjacent] != opponent:
                continue
            captured = _chain_without_liberties(board, adjacent, neighbors)
            if captured is not None:
                for stone in captured:
                    board[stone] = EMPTY
                    position_hash ^= stones[stone][opponent - 1]

        if _chain_without_liberties(board, move, neighbors) is not None:
            raise IllegalMove("Suicide is illegal")

        position = (position_hash, bytes(board))
        if position in self._history:
            raise IllegalMove("Positional superko")
        return position

    def play(self, move: int) -> "GameState":
        if self.is_over:
            raise IllegalMove("The game is over")
        try:
            move = index(move)
        except TypeError as error:
            raise IllegalMove("Move must be an integer") from error
        if not 0 <= move <= self.pass_move:
            raise IllegalMove(f"Invalid move index: {move}")
        history = self._history
        if move == self.pass_move:
            position_hash, board = self.position_hash, self._position
            passes = self.consecutive_passes + 1
        else:
            position_hash, board = self._play_point(move)
            history = history | {(position_hash, board)}
            passes = 0
        return replace(
            self,
            to_move=BLACK + WHITE - self.to_move,
            move_count=self.move_count + 1,
            last_move=move,
            consecutive_passes=passes,
            position_hash=position_hash,
            _position=board,
            _history=history,
        )

    def legal_moves(self) -> list[int]:
        if self.is_over:
            return []
        legal = []
        for move, stone in enumerate(self._position):
            if stone != EMPTY:
                continue
            try:
                self._play_point(move)
            except IllegalMove:
                continue
            legal.append(move)
        legal.append(self.pass_move)
        return legal

    def score(self) -> Score:
        """Count stones and exclusively surrounded empty regions."""
        neighbors, _ = _board_tables(self.size)
        points = [0, self._position.count(BLACK), self._position.count(WHITE)]
        visited = set()
        for start, stone in enumerate(self._position):
            if stone != EMPTY or start in visited:
                continue
            visited.add(start)
            pending = [start]
            borders = set()
            area = 0
            while pending:
                area += 1
                for adjacent in neighbors[pending.pop()]:
                    color = self._position[adjacent]
                    if color != EMPTY:
                        borders.add(color)
                    elif adjacent not in visited:
                        visited.add(adjacent)
                        pending.append(adjacent)
            if len(borders) == 1:
                points[borders.pop()] += area
        return Score(points[BLACK], points[WHITE] + self.rules.komi)
