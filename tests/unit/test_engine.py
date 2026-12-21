import numpy as np
import pytest

from goarena.engine import BLACK, EMPTY, WHITE, GameState, IllegalMove, Rules


def position(diagram: str, to_move: int = BLACK) -> GameState:
    rows = diagram.split()
    state = GameState(len(rows))
    for move, stone in enumerate("".join(rows)):
        if stone == ".":
            continue
        color = {"X": BLACK, "O": WHITE}[stone]
        if color != state.to_move:
            state = state.play(state.pass_move)
        state = state.play(move)
    if state.to_move != to_move:
        state = state.play(state.pass_move)
    return state


@pytest.mark.parametrize("size", [5, 9, 19])
def test_board_is_read_only_and_play_preserves_old_position(size):
    state = GameState(size)
    played = state.play(np.int64(size))
    assert state.board.shape == (size, size)
    assert state.board.dtype == np.int8
    assert state.board[1, 0] == EMPTY
    assert played.board[1, 0] == BLACK
    assert played.to_move == WHITE
    with pytest.raises(ValueError):
        played.board.setflags(write=True)
    with pytest.raises(IllegalMove, match="occupied"):
        played.play(size)


@pytest.mark.parametrize(
    "diagram, move, captured",
    [
        (
            """
     O....
     X....
     .....
     .....
     .....
     """,
            1,
            [0],
        ),
        (
            """
     .OO..
     .XX..
     .....
     .....
     .....
     """,
            0,
            [],
        ),
        (
            """
     XOO..
     .XX..
     .....
     .....
     .....
     """,
            3,
            [1, 2],
        ),
    ],
)
def test_capture_on_edge_and_corner(diagram, move, captured):
    state = position(diagram)
    played = state.play(move)
    assert played.board.flat[move] == BLACK
    expected = state.board.copy()
    expected.flat[move] = BLACK
    for point in captured:
        expected.flat[point] = EMPTY
    np.testing.assert_array_equal(played.board, expected)


def test_suicide_is_illegal_but_capturing_is_legal():
    state = position("""
        .O...
        O....
        .....
        .....
        .....
    """)
    assert 0 not in state.legal_moves()
    with pytest.raises(IllegalMove, match="Suicide"):
        state.play(0)

    state = position(
        """
        .XXO.
        XOO..
        .XXO.
        .....
        .....
    """,
        WHITE,
    )
    # Black's play fills its last liberty but captures the two white stones.
    state = state.play(9)
    assert state.play(8).board[1, 1] == EMPTY


def test_ko_rejects_immediate_recapture():
    state = position("""
        .XO..
        XO.O.
        .XO..
        .....
        .....
    """)
    played = state.play(7)
    assert played.board[1, 1] == EMPTY
    with pytest.raises(IllegalMove, match="superko"):
        played.play(6)
    assert 6 not in played.legal_moves()


def test_snapback_recaptures_a_larger_chain():
    state = position("""
        .........
        ..XOO....
        .XO.XO...
        ..XOO....
        .........
        .........
        .........
        .........
        .........
    """)
    played = state.play(21).play(20)
    assert list(played.board[2, 2:5]) == [WHITE, EMPTY, EMPTY]


def test_positional_superko_rejects_a_six_move_cycle():
    state = position("""
        .XO...OX.
        XO.O.OX.X
        .XO...OX.
        .........
        .........
        .XO......
        XO.O.....
        .XO......
        .........
    """)
    for move in [11, 16, 56, 10, 15]:
        state = state.play(move)
    with pytest.raises(IllegalMove, match="superko"):
        state.play(55)


def test_position_hash_depends_only_on_stones():
    first = GameState(5).play(0).play(4).play(5).play(9)
    second = GameState(5).play(5).play(9).play(0).play(4)
    assert first.position_hash == second.position_hash
    np.testing.assert_array_equal(first.board, second.board)


def test_passes_end_the_game_and_a_point_resets_the_pass_count():
    state = GameState(5)
    played = state.play(25).play(0).play(25)
    assert not played.is_over
    assert 25 in played.legal_moves()
    finished = played.play(25)
    assert finished.is_over
    assert finished.legal_moves() == []
    with pytest.raises(IllegalMove, match="over"):
        finished.play(25)


def test_game_ends_at_the_move_cap():
    class ShortGame(Rules):
        def move_limit(self, size):
            return 2

    assert Rules().move_limit(9) == 324
    state = GameState(5, rules=ShortGame()).play(0).play(1)
    assert state.is_over
    assert state.legal_moves() == []


def test_area_scores_stones_and_territory_and_excludes_shared_regions():
    state = position("""
        .X.O.
        XX.OO
        .....
        .....
        .....
    """)
    score = state.score()
    assert score.black == 4
    assert score.white == 11.5
    assert score.winner == WHITE
    assert GameState(5).score() == (0, 7.5)
