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
from goarena.tournament import bot_files, run_tournament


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


def _new_folder(parent: Path) -> Path:
    parent.mkdir(parents=True, exist_ok=True)
    number = 1
    while True:
        folder = parent / f"tournament-{number}"
        try:
            folder.mkdir()
            return folder
        except FileExistsError:
            number += 1


def _tournament(args: argparse.Namespace) -> int:
    if len(bot_files(args.folder)) < 2:
        print(f"goarena: {args.folder} needs at least two bot files", file=sys.stderr)
        return 2
    out = _new_folder(args.out)

    def progress(game: dict) -> None:
        print(f"{game['file']}: {game['winner_bot']} wins ({game['reason']})", file=sys.stderr)

    report = run_tournament(
        args.folder,
        out,
        games=args.games,
        seed=args.seed,
        size=args.size,
        komi=args.komi,
        time_limit=args.time_limit,
        jobs=args.jobs,
        on_game=progress,
    )
    if args.json:
        print(json.dumps(report | {"out": str(out)}))
        return 0
    print(
        f"{args.size}x{args.size}, Chinese area scoring, positional superko, komi {args.komi:g}, "
        f"{args.time_limit:g}s per move, seed {args.seed}"
    )
    width = max(len(row["bot"]) for row in report["standings"])
    print(f"    {'Bot':<{width}}  Rating  W-L")
    for row in report["standings"]:
        record = f"{row['wins']}-{row['losses']}"
        print(f"{row['rank']:>2}. {row['bot']:<{width}}  {row['rating']:>6.0f}  {record}")
    print(f"Saved {out}")
    return 0


def _serve(args: argparse.Namespace) -> int:
    from goarena.web.server import serve

    try:
        serve(bots=args.bots, runs=args.runs, port=args.port)
    except OSError as error:
        print(f"goarena: cannot serve on port {args.port}: {error.strerror}", file=sys.stderr)
        return 2
    return 0


def _positive(value: str) -> int:
    if not value.isdigit() or int(value) < 1:
        raise argparse.ArgumentTypeError("must be a whole number of at least 1")
    return int(value)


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

    tour = commands.add_parser("tournament", help="Round robin over a folder of bot files")
    tour.add_argument("folder", type=Path, help="folder of bot files")
    tour.add_argument("--games", type=_positive, default=2, help="games per colour per pair")
    tour.add_argument("--seed", type=int, default=0)
    tour.add_argument("--size", type=_size, default=9)
    tour.add_argument("--komi", type=float, default=7.5)
    tour.add_argument("--time-limit", type=float, default=5.0, help="seconds per move")
    tour.add_argument("--jobs", type=_positive, default=1, help="games to run at once")
    tour.add_argument("--out", type=Path, default=Path("runs"))
    tour.add_argument("--json", action="store_true", help="print the results as JSON")
    tour.set_defaults(run=_tournament)

    serve = commands.add_parser("serve", help="Open the web board on 127.0.0.1")
    serve.add_argument("--port", type=int, help="default: 8000, or a free port if that is taken")
    serve.add_argument("--bots", type=Path, default=Path("bots"), help="folder of bot files")
    serve.add_argument("--runs", type=Path, default=Path("runs"), help="folder of saved games")
    serve.set_defaults(run=_serve)

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
