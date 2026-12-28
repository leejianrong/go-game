import pytest

from goarena.agents import Agent, Resign
from goarena.match import Result, play_match
from goarena.sgf import read_sgf


class Scripted(Agent):
    def __init__(self, name, moves):
        self.name = name
        self._moves = list(moves)

    def select_move(self, state, time_limit=None):
        move = self._moves.pop(0)
        if isinstance(move, Exception):
            raise move
        return state.pass_move if move is None else move


def test_scripted_bots_produce_the_expected_moves_and_score():
    result = play_match(Scripted("a", [12, None]), Scripted("b", [None]), size=5)
    assert result.moves == (12, 25, 25)
    assert (result.winner, result.reason) == ("black", "score")
    assert (result.black_score, result.white_score) == (25, 7.5)


@pytest.mark.parametrize(
    ("move", "reason"),
    [
        (0, "illegal_move"),
        (99, "illegal_move"),
        ("x", "illegal_move"),
        (Resign(), "resign"),
        (RuntimeError("boom"), "crash"),
    ],
)
def test_a_misbehaving_bot_loses_with_the_reason(move, reason):
    result = play_match(Scripted("a", [0]), Scripted("b", [move]), size=5)
    assert (result.winner, result.reason) == ("black", reason)
    assert result.moves == (0,)
    assert read_sgf(result.sgf()).replay().move_count == 1


def test_a_slow_move_times_out(monkeypatch):
    ticks = iter([0.0, 2.0])
    monkeypatch.setattr("goarena.match.time.monotonic", lambda: next(ticks))
    result = play_match(Scripted("a", [0]), Scripted("b", []), size=5, time_limit=1)
    assert (result.winner, result.reason) == ("white", "timeout")
    assert "RE[W+T]" in result.sgf()


def test_names_with_sgf_syntax_survive():
    result = play_match(Scripted("a]\\", [None]), Scripted("b", [None]), size=5)
    assert read_sgf(result.sgf()).moves == (25, 25)


def test_result_json_shape():
    result = Result("a", "b", "white", "score", 3, 7.5, (25, 25), 5, 7.5)
    assert result.as_dict() == {
        "black": "a",
        "white": "b",
        "winner": "white",
        "reason": "score",
        "score": {"black": 3, "white": 7.5},
        "moves": 2,
        "size": 5,
        "komi": 7.5,
        "detail": "",
    }
