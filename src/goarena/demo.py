"""Play one game between two random agents: python -m goarena.demo [--seed N] [--out game.sgf]."""

import argparse
from pathlib import Path

from goarena.agents import RandomAgent
from goarena.cli import render_ascii
from goarena.engine import BLACK, GameState
from goarena.sgf import write_sgf


def play_game(black, white, size: int = 9) -> tuple[GameState, list[int]]:
    state, moves = GameState(size=size), []
    while not state.is_over:
        agent = black if state.to_move == BLACK else white
        move = agent.select_move(state)
        state = state.play(move)
        moves.append(move)
    return state, moves


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--size", type=int, default=9)
    parser.add_argument("--out", type=Path, help="write the game as SGF")
    args = parser.parse_args(argv)

    state, moves = play_game(RandomAgent(args.seed), RandomAgent(args.seed + 1), size=args.size)
    print(render_ascii(state))
    score = state.score()
    winner = "Black" if score.winner == BLACK else "White"
    print(f"{len(moves)} moves. Black {score.black}, White {score.white:g}. {winner} wins")
    if args.out:
        args.out.write_text(write_sgf(moves, size=args.size, komi=state.rules.komi))
        print(f"Saved {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
