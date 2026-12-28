from goarena.web.frames import frames


def test_frames_track_stones_captures_and_turn():
    positions = frames([1, 0, 5, 25], size=5, komi=7.5)
    assert len(positions) == 5
    assert positions[0]["board"] == "." * 25 and positions[0]["move"] is None
    assert positions[3]["board"][:6] == ".X...X"
    assert positions[3]["captures"] == {"black": 1, "white": 0}
    assert positions[4]["to_move"] == "black" and positions[4]["move"] == 25
