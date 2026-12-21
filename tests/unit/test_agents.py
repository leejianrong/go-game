from goarena.agents import RandomAgent
from goarena.engine import BLACK, GameState
from goarena.sgf import move_from_sgf


def test_same_seed_gives_same_move():
    state = GameState()
    assert RandomAgent(3).select_move(state) == RandomAgent(3).select_move(state)


def test_never_fills_its_own_eye_and_passes_when_only_eyes_remain():
    # Black owns a whole 5x5 board except two single-point eyes; white only passes.
    eyes = {move_from_sgf(m, 5) for m in ("cb", "dd")}
    state = GameState(size=5)
    for point in range(25):
        if point not in eyes:
            state = state.play(point).play(state.pass_move)
    assert state.to_move == BLACK
    assert {move for move in state.legal_moves() if move != state.pass_move} == eyes
    for seed in range(20):
        assert RandomAgent(seed).select_move(state) == state.pass_move
