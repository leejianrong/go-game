import gymnasium as gym
import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

import goarena.env  # noqa: F401 - registers goarena/Go-v0

pytestmark = pytest.mark.integration


def test_passes_the_gymnasium_checker():
    check_env(gym.make("goarena/Go-v0", board_size=5, agent_color="random").unwrapped)


def test_100_masked_random_episodes_end_with_a_win_or_loss():
    env = gym.make("goarena/Go-v0", board_size=5, agent_color="random")
    rng = np.random.default_rng(0)
    for episode in range(100):
        observation, _ = env.reset(seed=episode)
        done = False
        while not done:
            action = rng.choice(np.flatnonzero(observation["action_mask"]))
            observation, reward, done, truncated, _ = env.step(action)
        assert reward in (1.0, -1.0) and not truncated
