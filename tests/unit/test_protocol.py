import pytest

from goarena.protocol import decode, encode


def test_a_move_request_round_trips_on_one_line():
    message = {"type": "move", "moves": [12], "time_limit": 2.5}
    line = encode(message)
    assert line.count("\n") == 1
    assert decode(line) == message


@pytest.mark.parametrize("line", ["hello", "[1]", ""])
def test_junk_is_rejected(line):
    with pytest.raises(ValueError):
        decode(line)
