import pytest

from goarena.agents import RandomAgent
from goarena.match import play_match
from goarena.sgf import read_sgf

pytestmark = pytest.mark.integration


def test_1000_seeded_random_games_finish_with_a_winner_and_round_trip_through_sgf():
    for seed in range(1000):
        result = play_match(RandomAgent(seed), RandomAgent(seed + 10_000))
        assert result.reason in ("score", "move_limit")
        assert result.black_score != result.white_score
        if seed % 50 == 0:
            replayed = read_sgf(result.sgf()).replay()
            assert replayed.is_over
            assert replayed.score() == (result.black_score, result.white_score)
