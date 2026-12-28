from goarena.engine import BLACK, WHITE, GameState
from goarena.mcts import MctsAgent
from goarena.minimax import MinimaxAgent


def position(moves, size=5):
    state = GameState(size=size)
    for move in moves:
        state = state.play(size * size if move is None else move)
    return state


def test_minimax_takes_a_forced_capture():
    # White's stone on the centre point (12) has one liberty left, at 13.
    state = position([7, 12, 11, 0, 17, 4])
    assert state.to_move == BLACK
    assert MinimaxAgent(depth=2, max_time=60).select_move(state) == 13


def test_bots_pass_only_when_it_wins():
    state = position([12, None])
    assert MctsAgent(max_playouts=10, seed=0).select_move(state) == 25
    state = position([None])
    assert state.to_move == WHITE
    assert MctsAgent(max_playouts=10, seed=0).select_move(state) == 25  # komi wins the empty board


def test_mcts_is_repeatable_with_a_seed_and_a_playout_cap():
    moves = {
        MctsAgent(max_time=60, max_playouts=200, seed=3).select_move(position([12]))
        for _ in range(2)
    }
    assert len(moves) == 1
