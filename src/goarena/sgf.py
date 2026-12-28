"""Read and write SGF game records for goarena."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from math import isfinite
from string import ascii_letters

from goarena.engine import GameState, IllegalMove, Rules

_TOKEN = re.compile(r"\s*(?:(?P<value>\[(?:\\[\s\S]|[^\\\]])*\])|(?P<symbol>[();]|[A-Z]+))")
_REAL = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")
_SETUP = {"AB", "AW", "AE", "HA", "PL"}


class SgfError(ValueError):
    """An SGF record is malformed or cannot be replayed under the engine's rules."""


def _axis(size: int) -> str:
    if not 1 <= size <= len(ascii_letters):
        raise ValueError("SGF board size must be between 1 and 52")
    return ascii_letters[:size]


def move_to_sgf(move: int, size: int) -> str:
    """Encode a board point or the pass action (size squared)."""
    axis = _axis(size)
    if move == size * size:
        return ""
    if not 0 <= move < size * size:
        raise ValueError(f"Invalid move index: {move}")
    row, col = divmod(move, size)
    return axis[col] + axis[row]


def move_from_sgf(value: str, size: int) -> int:
    """Decode a move value, accepting legacy 'tt' passes on boards up to 19."""
    axis = _axis(size)
    if value == "" or (value == "tt" and size <= 19):
        return size * size
    if len(value) != 2 or any(letter not in axis for letter in value):
        raise ValueError(f"Invalid SGF move: {value!r}")
    col, row = value
    return axis.index(row) * size + axis.index(col)


@dataclass(frozen=True)
class SgfGame:
    size: int
    komi: float
    moves: tuple[int, ...]
    result: str | None = None
    black: str | None = None
    white: str | None = None

    def replay(self) -> GameState:
        state = GameState(size=self.size, rules=Rules(komi=self.komi))
        for number, move in enumerate(self.moves, start=1):
            try:
                state = state.play(move)
            except IllegalMove as error:
                raise SgfError(f"Move {number}: {error}") from error
        return state


class _Parser:
    def __init__(self, text: str):
        self.text = text.strip()
        self.offset = 0
        self.token = self._next()

    def _next(self) -> str:
        if self.offset == len(self.text):
            return ""
        match = _TOKEN.match(self.text, self.offset)
        if match is None:
            raise SgfError(f"Invalid SGF syntax near character {self.offset + 1}")
        self.offset = match.end()
        return match["value"] or match["symbol"]

    def _take(self) -> str:
        token = self.token
        self.token = self._next()
        return token

    def _expect(self, token: str) -> None:
        if self.token != token:
            raise SgfError(f"Expected {token!r}, found {self.token or 'end of file'!r}")
        self._take()

    def _node(self) -> dict[str, list[str]]:
        self._expect(";")
        properties: dict[str, list[str]] = {}
        while self.token and "A" <= self.token[0] <= "Z":
            name = self._take()
            if name in properties:
                raise SgfError(f"Duplicate {name} property")
            values = []
            while self.token.startswith("["):
                value = self._take()[1:-1]
                values.append(re.sub(r"\\(?:\r\n|\n\r|[\r\n]|([\s\S]))", r"\1", value))
            if not values:
                raise SgfError(f"Missing value for {name}")
            properties[name] = values
        return properties

    def _tree(self, main_line: list[dict[str, list[str]]] | None) -> None:
        self._expect("(")
        if self.token != ";":
            raise SgfError("Expected an SGF node")
        while self.token == ";":
            node = self._node()
            if main_line is not None:
                main_line.append(node)
        if self.token == "(":
            self._tree(main_line)
            while self.token == "(":
                self._tree(None)
        self._expect(")")

    def main_line(self) -> list[dict[str, list[str]]]:
        nodes: list[dict[str, list[str]]] = []
        try:
            self._tree(nodes)
            while self.token:
                self._tree(None)
        except RecursionError as error:
            raise SgfError("SGF variations are nested too deeply") from error
        return nodes


def _single_value(node: dict[str, list[str]], name: str, default: str = "") -> str:
    if name not in node:
        return default
    values = node[name]
    if len(values) != 1:
        raise SgfError(f"Expected one value for {name}")
    return values[0].strip()


def read_sgf(text: str) -> SgfGame:
    """Read the first game's main line. Replay applies goarena's rules."""
    nodes = _Parser(text.removeprefix("\ufeff")).main_line()
    root = nodes[0]
    if _single_value(root, "GM", "1") != "1":
        raise SgfError("Expected a Go game (GM[1])")
    size_text = _single_value(root, "SZ", "19")
    if not re.fullmatch(r"[0-9]{1,2}", size_text) or not 5 <= int(size_text) <= 19:
        raise SgfError("Expected a square board from 5×5 to 19×19")
    size = int(size_text)

    komi = Rules().komi
    result = None
    names = {"PB": None, "PW": None}
    moves = []
    for node in nodes:
        if _SETUP.intersection(node):
            raise SgfError(
                "Setup stones, handicap and changes to the player to move are unsupported"
            )
        if "KM" in node:
            value = _single_value(node, "KM")
            if not _REAL.fullmatch(value) or not isfinite(float(value)):
                raise SgfError(f"Invalid komi: {value!r}")
            komi = float(value)
        if "RE" in node:
            result = _single_value(node, "RE")
        for name in names:
            if name in node:
                names[name] = _single_value(node, name)
        if "B" not in node and "W" not in node:
            continue
        color = "W" if len(moves) % 2 else "B"
        if color not in node or ("B" in node and "W" in node):
            raise SgfError(f"Move {len(moves) + 1}: expected a single {color} move")
        try:
            moves.append(move_from_sgf(_single_value(node, color), size))
        except ValueError as error:
            raise SgfError(f"Move {len(moves) + 1}: {error}") from error

    return SgfGame(size, komi, tuple(moves), result, names["PB"], names["PW"])


def _text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("]", "\\]")


def write_sgf(
    moves: Iterable[int],
    *,
    size: int = 9,
    komi: float = 7.5,
    black: str | None = None,
    white: str | None = None,
    result: str | None = None,
    comment: str | None = None,
) -> str:
    """Write a linear FF[4] record from an alternating sequence starting with Black.

    Without a result, a finished game records its area score.
    """
    if not isfinite(komi):
        raise SgfError("Komi must be finite")
    game = SgfGame(size, komi, tuple(moves))
    final = game.replay()
    root = f"(;FF[4]GM[1]CA[UTF-8]SZ[{size}]KM[{Decimal(str(komi)):f}]RU[Chinese]"
    if result is None and final.is_over:
        score = final.score()
        margin = score.black - score.white
        result = "0"
        if margin:
            winner = "B" if margin > 0 else "W"
            result = f"{winner}+{Decimal(str(abs(margin))):f}"
    for name, value in (("PB", black), ("PW", white), ("RE", result), ("C", comment)):
        if value is not None:
            root += f"{name}[{_text(value)}]"
    nodes = (
        f";{'W' if number % 2 else 'B'}[{move_to_sgf(move, size)}]"
        for number, move in enumerate(game.moves)
    )
    return root + "".join(nodes) + ")\n"
