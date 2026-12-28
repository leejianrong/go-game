import importlib.util
import random
import time
from pathlib import Path

import numpy as np
import pytest

from goarena.agents import RandomAgent, load_agent
from goarena.engine import BLACK, GameState
from goarena.match import play_match
from goarena.mcts import MctsAgent
from goarena.minimax import MinimaxAgent

pytestmark = pytest.mark.integration

ROOT = Path(__file__).parents[2]
LIMIT = 0.2


@pytest.mark.parametrize("make", [MctsAgent, MinimaxAgent])
def test_100_positions_get_legal_moves_within_the_limit(make):
    agent, rng = make(), random.Random(0)
    agent.reset(9, BLACK, 7.5)
    checked = 0
    while checked < 100:
        state = GameState()
        for _ in range(rng.randrange(120)):
            if state.is_over:
                break
            state = state.play(rng.choice(state.legal_moves()))
        if state.is_over:
            continue
        started = time.monotonic()
        move = agent.select_move(state, LIMIT)
        assert time.monotonic() - started <= LIMIT * 1.1
        assert move in state.legal_moves()
        checked += 1


def test_mcts_beats_random_from_both_sides():
    """A quick strength check; the full 20-game match is scripts/strength.py."""
    for seed, mcts_is_black in enumerate((True, False)):
        agents = [MctsAgent(max_time=60, max_playouts=150), RandomAgent()]
        if not mcts_is_black:
            agents.reverse()
        result = play_match(*agents, size=5, seed=seed)
        assert result.winner == ("black" if mcts_is_black else "white"), result


def test_template_masks_illegal_actions_before_choosing():
    spec = importlib.util.spec_from_file_location(
        "template", ROOT / "templates/checkpoint_agent.py"
    )
    template = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(template)
    agent = template.make_agent()
    agent.reset(5, BLACK, 7.5)
    state = GameState(size=5).play(12)  # the centre, the stand-in's favourite, is taken
    agent.policy = lambda observation: np.where(np.arange(26) == 12, 100.0, np.arange(26) == 3)
    assert agent.select_move(state) == 3


def test_every_shipped_bot_and_the_template_load():
    files = [*(ROOT / "bots").glob("*.py"), ROOT / "templates/checkpoint_agent.py"]
    assert len(files) == 4
    for path in files:
        load_agent(path)
