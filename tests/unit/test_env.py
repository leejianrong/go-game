import numpy as np
import pytest

from goarena.agents import Agent, Resign
from goarena.env import GoEnv


class Passes(Agent):
    def select_move(self, state, time_limit=None):
        return state.pass_move


class Plays(Agent):
    def __init__(self, move):
        self.move = move

    def select_move(self, state, time_limit=None):
        if isinstance(self.move, Exception):
            raise self.move
        return self.move


def test_mask_allows_pass_and_refuses_occupied_points():
    env = GoEnv(board_size=5, opponent=Plays(0))
    env.reset()
    observation, *_ = env.step(12)
    mask = observation["action_mask"]
    assert mask[25] and mask[1]
    assert not mask[0] and not mask[12]


@pytest.mark.parametrize(("color", "black_plane"), [("black", 1), ("white", 0)])
def test_planes_are_from_your_side(color, black_plane):
    env = GoEnv(board_size=5, opponent=Plays(12), agent_color=color)
    observation, _ = env.reset()
    if color == "black":
        observation, *_ = env.step(0)
    own, opponent, last, is_black = observation["board"]
    assert opponent[2, 2] == 1 and last[2, 2] == 1
    assert own.sum() == (color == "black")
    assert np.all(is_black == black_plane)


def test_masked_action_raises_or_loses():
    for illegal in ("raise", "loss"):
        env = GoEnv(board_size=5, opponent=Plays(12), agent_color="white", illegal=illegal)
        env.reset()
        if illegal == "raise":
            with pytest.raises(ValueError, match="occupied"):
                env.step(12)
        else:
            assert env.step(12)[1:3] == (-1.0, True)


def test_rewards_and_resignation():
    env = GoEnv(board_size=5, opponent=Passes())
    env.reset()
    assert env.step(25)[1:3] == (-1.0, True)  # empty board: white wins on komi
    with pytest.raises(RuntimeError):
        env.step(25)
    env.reset()
    env.step(12)
    assert env.step(25)[1:3] == (1.0, True)
    env = GoEnv(board_size=5, opponent=Plays(Resign()))
    env.reset()
    assert env.step(12)[1:3] == (1.0, True)
