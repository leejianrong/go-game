"""Turn a move list into the per-move positions the browser draws."""

from collections.abc import Iterable

from goarena.engine import BLACK, WHITE, GameState, Rules


def frame(state: GameState, previous: dict | None = None) -> dict:
    """One position: stones, who is next, running captures and area."""
    board = "".join(".XO"[stone] for stone in state.board.ravel())
    captures = dict(previous["captures"]) if previous else {"black": 0, "white": 0}
    move = state.last_move
    if previous and move is not None:
        mover, taken = ("black", "O") if state.to_move == WHITE else ("white", "X")
        captures[mover] += previous["board"].count(taken) - board.count(taken)
    score = state.score()
    return {
        "board": board,
        "move": move,
        "to_move": "black" if state.to_move == BLACK else "white",
        "captures": captures,
        "area": {"black": score.black, "white": score.white},
    }


def frames(moves: Iterable[int], size: int, komi: float) -> list[dict]:
    """The empty board followed by the position after each move."""
    state = GameState(size=size, rules=Rules(komi=komi))
    result = [frame(state)]
    for move in moves:
        state = state.play(move)
        result.append(frame(state, result[-1]))
    return result
