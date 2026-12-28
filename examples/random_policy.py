"""A masked random policy against the random opponent: the loop to replace with your RL agent."""

import argparse
import time

import gymnasium as gym
import numpy as np

import goarena.env  # noqa: F401 - registers goarena/Go-v0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=int, default=100)
    parser.add_argument("--size", type=int, default=9)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    env = gym.make("goarena/Go-v0", board_size=args.size, agent_color="random")
    rng = np.random.default_rng(args.seed)
    wins = steps = 0
    started = time.perf_counter()
    for episode in range(args.episodes):
        observation, _ = env.reset(seed=args.seed + episode)
        done = False
        while not done:
            action = rng.choice(np.flatnonzero(observation["action_mask"]))
            observation, reward, done, _, _ = env.step(action)
            steps += 1
        wins += reward > 0
    rate = steps / (time.perf_counter() - started)
    print(f"{args.episodes} episodes, win rate {wins / args.episodes:.0%}, {rate:.0f} steps/s")


if __name__ == "__main__":
    main()
