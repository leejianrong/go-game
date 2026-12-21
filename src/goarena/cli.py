"""Terminal commands for goarena."""

import argparse
import sys
from pathlib import Path

from goarena.engine import BLACK, GameState
from goarena.sgf import SgfError, read_sgf


def render_ascii(state: GameState) -> str:
    """Render black (X), white (O) and empty (.) intersections."""
    stones = ".XO"
    columns = "ABCDEFGHJKLMNOPQRST"[: state.size]
    width = len(str(state.size))
    rows = [" " * (width + 1) + " ".join(columns)]
    for number, row in zip(range(state.size, 0, -1), state.board):
        rows.append(f"{number:>{width}} " + " ".join(stones[stone] for stone in row))
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="goarena", description="Go game tools")
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("show", help="Replay an SGF and show its final board")
    show.add_argument("file", type=Path, help="SGF file")
    args = parser.parse_args(argv)

    try:
        data = args.file.read_bytes()
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("latin-1")
        game = read_sgf(text)
        state = game.replay()
    except (OSError, SgfError) as error:
        print(f"goarena: {args.file}: {error}", file=sys.stderr)
        return 2

    print(render_ascii(state))
    score = state.score()
    print(f"Area score: Black {score.black}, White {score.white:g} (komi {game.komi:g})")
    if game.result:
        print(f"Recorded result: {game.result}")
    elif state.is_over:
        if score.winner is None:
            print("Draw")
        else:
            print("Black wins" if score.winner == BLACK else "White wins")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
