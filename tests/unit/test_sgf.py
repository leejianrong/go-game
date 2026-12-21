import pytest

from goarena.engine import GameState, Rules
from goarena.sgf import SgfError, move_from_sgf, move_to_sgf, read_sgf, write_sgf


@pytest.mark.parametrize("size", [5, 9, 19])
def test_every_point_and_pass_round_trip(size):
    for move in range(size * size + 1):
        assert move_from_sgf(move_to_sgf(move, size), size) == move


def test_column_precedes_row():
    assert move_to_sgf(11, 9) == "cb"
    assert move_from_sgf("cb", 9) == 11


def test_pass_and_legacy_pass():
    assert move_to_sgf(81, 9) == ""
    assert move_from_sgf("tt", 19) == 361
    assert move_from_sgf("tt", 20) == 399


@pytest.mark.parametrize("value", ["a", "abc", "aj", "ja", "A1"])
def test_invalid_coordinates(value):
    with pytest.raises(ValueError):
        move_from_sgf(value, 9)


@pytest.mark.parametrize("move", [-1, 82])
def test_invalid_index(move):
    with pytest.raises(ValueError):
        move_to_sgf(move, 9)


@pytest.mark.parametrize("size", [5, 9, 19])
def test_finished_game_round_trips_board_and_score(size):
    moves = (1, 0, size, size * size, size * size)
    expected = GameState(size, rules=Rules(6.5))
    for move in moves:
        expected = expected.play(move)
    record = read_sgf(write_sgf(iter(moves), size=size, komi=6.5))
    replayed = record.replay()

    assert record.moves == moves
    assert record.result == f"B+{size * size - 6.5}"
    assert replayed.board.tolist() == expected.board.tolist()
    assert replayed.board[0, 0] == 0
    assert replayed.score() == expected.score()
    assert replayed.is_over


def test_first_game_main_line_with_escapes_annotations_and_legacy_pass():
    record = read_sgf(
        r"(;FF[4]GM[1]SZ[9]C[escaped \];W[zz and a backslash \\]TR[aa][bb]"
        "(;B[ab](;W[tt])(;W[cc]))(;B[dd])) (;SZ[5];B[ba])"
    )
    assert record.moves == (9, 81)
    assert record.replay().board[1, 0] == 1


def test_unfinished_record_has_no_result():
    record = read_sgf(write_sgf([0]))
    assert record.result is None
    assert not record.replay().is_over


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "Expected"),
        ("(;C[unfinished", "SGF syntax"),
        ("(;SZ[9];B[aa]", "end of file"),
        ("(;SZ[9]SZ[19])", "Duplicate SZ"),
        ("(;GM[2])", "Expected a Go game"),
        ("(;SZ[9:13])", "square board"),
        ("(;KM[NaN])", "Invalid komi"),
        ("(;SZ[9]AB[aa])", "Setup stones"),
        ("(;SZ[9];B[ja])", "Move 1"),
        ("(;SZ[9];B[aa][ab])", "Expected one value"),
        ("(;SZ[9];W[aa])", "expected a single B move"),
    ],
)
def test_invalid_record(text, message):
    with pytest.raises(SgfError, match=message):
        read_sgf(text)


def test_replay_reports_the_number_of_an_illegal_move():
    record = read_sgf("(;SZ[9];B[aa];W[aa])")
    with pytest.raises(SgfError, match="Move 2: Point is occupied"):
        record.replay()
