"""Benchmark random playouts on 9x9. Exits 1 if below --min moves/s (default 2000, see ADR-0001)."""

import argparse
import sys
import time

from goarena.agents import RandomAgent
from goarena.match import play_match


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=50)
    parser.add_argument("--min", type=float, default=2000)
    args = parser.parse_args()

    moves = 0
    start = time.perf_counter()
    for seed in range(args.games):
        moves += len(play_match(RandomAgent(seed), RandomAgent(seed + 10_000)).moves)
    rate = moves / (time.perf_counter() - start)
    print(f"{args.games} games, {moves} moves, {rate:.0f} moves/s (floor {args.min:g})")
    return 0 if rate >= args.min else 1


if __name__ == "__main__":
    sys.exit(main())
