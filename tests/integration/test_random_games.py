import pytest

from goarena.agents import RandomAgent
from goarena.demo import play_game
from goarena.sgf import read_sgf, write_sgf

pytestmark = pytest.mark.integration


def test_1000_seeded_random_games_finish_with_a_winner_and_round_trip_through_sgf():
    for seed in range(1000):
        state, moves = play_game(RandomAgent(seed), RandomAgent(seed + 10_000))
        assert state.is_over
        assert state.score().winner is not None
        if seed % 50 == 0:
            replayed = read_sgf(write_sgf(moves)).replay()
            assert replayed.board.tolist() == state.board.tolist()
            assert replayed.score() == state.score()
