"""Play a bot file against another, swapping colours, and report the wins.

The V8 acceptance check: uv run python scripts/strength.py bots/mcts_bot.py bots/random_bot.py
"""

import argparse
from pathlib import Path

from goarena.agents import load_agent
from goarena.match import play_match


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bot", type=Path)
    parser.add_argument("opponent", type=Path)
    parser.add_argument("--games", type=int, default=20)
    parser.add_argument("--size", type=int, default=9)
    parser.add_argument("--time-limit", type=float, default=2.0)
    args = parser.parse_args()

    wins = 0
    for number in range(args.games):
        agents = [load_agent(args.bot), load_agent(args.opponent)]
        side = "black" if number % 2 == 0 else "white"
        if side == "white":
            agents.reverse()
        result = play_match(*agents, size=args.size, time_limit=args.time_limit, seed=number)
        wins += result.winner == side
        print(
            f"game {number + 1}: {'won' if result.winner == side else 'lost'} as {side} "
            f"({result.reason}, {len(result.moves)} moves)",
            flush=True,
        )
    print(f"{args.bot.stem} won {wins} of {args.games}")


if __name__ == "__main__":
    main()
