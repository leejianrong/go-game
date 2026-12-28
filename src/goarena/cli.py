"""Terminal commands for goarena."""

import argparse
import json
import random
import sys
from pathlib import Path

from goarena.agents import BotLoadError, load_agent
from goarena.engine import BLACK, GameState
from goarena.match import play_match, save_sgf
from goarena.remote import RemoteAgent, write_log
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


def _show(args: argparse.Namespace) -> int:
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


def _play(args: argparse.Namespace) -> int:
    load = RemoteAgent if args.isolate else load_agent
    agents = []
    try:
        for path in (args.black, args.white):
            agents.append(load(path))
    except BotLoadError as error:
        print(f"goarena: {error}", file=sys.stderr)
        for agent in agents:
            if args.isolate:
                agent.close()
        return 2
    black, white = agents
    seed = random.randrange(2**32) if args.seed is None else args.seed
    result = play_match(
        black,
        white,
        size=args.size,
        komi=args.komi,
        time_limit=args.time_limit,
        seed=seed,
    )
    path = save_sgf(result, args.out, f"{args.black.stem}-vs-{args.white.stem}")
    if args.isolate:
        write_log(path, black=black.close(), white=white.close())
    if args.json:
        print(json.dumps(result.as_dict() | {"seed": seed, "sgf": str(path)}))
        return 0
    print(render_ascii(read_sgf(result.sgf()).replay()))
    score = ""
    if result.black_score is not None:
        score = f" Black {result.black_score:g}, White {result.white_score:g}."
    print(f"{len(result.moves)} moves.{score} {result.winner.title()} wins ({result.reason})")
    if result.detail:
        print(result.detail)
    print(f"Saved {path} (seed {seed})")
    return 0


def _serve(args: argparse.Namespace) -> int:
    from goarena.web.server import serve

    serve(bots=args.bots, runs=args.runs, port=args.port)
    return 0


def _size(value: str) -> int:
    if not value.isdigit() or not 5 <= int(value) <= 19:
        raise argparse.ArgumentTypeError("board size must be between 5 and 19")
    return int(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="goarena", description="Go game tools")
    commands = parser.add_subparsers(dest="command", required=True)

    show = commands.add_parser("show", help="Replay an SGF and show its final board")
    show.add_argument("file", type=Path, help="SGF file")
    show.set_defaults(run=_show)

    play = commands.add_parser("play", help="Play one game between two bot files")
    play.add_argument("black", type=Path, help="bot file playing black")
    play.add_argument("white", type=Path, help="bot file playing white")
    play.add_argument("--size", type=_size, default=9)
    play.add_argument("--komi", type=float, default=7.5)
    play.add_argument("--time-limit", type=float, default=5.0, help="seconds per move")
    play.add_argument("--seed", type=int, help="random seed (default: a new one, printed)")
    play.add_argument("--out", type=Path, default=Path("runs"), help="folder for the SGF")
    play.add_argument("--isolate", action="store_true", help="run each bot in its own process")
    play.add_argument("--json", action="store_true", help="print the result as JSON")
    play.set_defaults(run=_play)

    serve = commands.add_parser("serve", help="Open the web board on 127.0.0.1")
    serve.add_argument("--port", type=int, default=8000, help="0 picks a free port")
    serve.add_argument("--bots", type=Path, default=Path("bots"), help="folder of bot files")
    serve.add_argument("--runs", type=Path, default=Path("runs"), help="folder of saved games")
    serve.set_defaults(run=_serve)

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
