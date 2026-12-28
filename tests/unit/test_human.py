import threading

import pytest

from goarena.agents import Resign
from goarena.engine import GameState, IllegalMove
from goarena.match import BotFailure
from goarena.web.human import HumanAgent


def waiting(agent):
    """Run select_move in a thread and return once it is waiting for a move."""
    outcome = []

    def run():
        try:
            outcome.append(agent.select_move(GameState(size=5).play(12)))
        except Exception as error:  # noqa: BLE001
            outcome.append(error)

    thread = threading.Thread(target=run)
    thread.start()
    while agent.state is None:
        thread.join(0.001)
    return thread, outcome


def test_returns_the_submitted_move_and_refuses_an_illegal_one():
    agent = HumanAgent()
    thread, outcome = waiting(agent)
    with pytest.raises(IllegalMove):
        agent.submit(12)
    agent.submit(6)
    thread.join()
    assert outcome == [6]
    with pytest.raises(ValueError, match="not your turn"):
        agent.submit(7)


def test_resign_is_raised():
    agent = HumanAgent()
    thread, outcome = waiting(agent)
    agent.resign()
    thread.join()
    assert isinstance(outcome[0], Resign)


def test_times_out():
    with pytest.raises(BotFailure, match="no move"):
        HumanAgent(timeout=0).select_move(GameState(size=5))
