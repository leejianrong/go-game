import pytest

from goarena.ratings import fit
from goarena.tournament import schedule


def test_fit_recovers_known_ratings():
    true = {"a": 1700, "b": 1500, "c": 1300}
    results = []
    for first, second in [("a", "b"), ("a", "c"), ("b", "c")]:
        chance = 1 / (1 + 10 ** ((true[second] - true[first]) / 400))
        won = round(chance * 1000)
        results += [(first, second)] * won + [(second, first)] * (1000 - won)
    ratings = fit(true, results)
    assert ratings == pytest.approx(true, abs=5)
    assert sum(ratings.values()) == pytest.approx(4500)


def test_an_unbeaten_player_has_a_finite_rating():
    ratings = fit(["a", "b"], [("a", "b")] * 4)
    assert 1500 < ratings["a"] < 2000


def test_schedule_gives_every_ordered_pair_the_same_number_of_games():
    games = schedule(["c", "a", "b"], 2, seed=1)
    pairs = [(g.black, g.white) for g in games]
    assert len(pairs) == 12 and len(set(pairs)) == 6
    assert all(pairs.count(pair) == 2 for pair in pairs)
    assert games == schedule(["a", "b", "c"], 2, seed=1)
    assert len({g.seed for g in games}) == 12
