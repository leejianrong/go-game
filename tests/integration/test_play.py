import json
import subprocess
import sys
from pathlib import Path

import pytest

from goarena.agents import BotLoadError, load_agent

pytestmark = pytest.mark.integration

OLD_BOT = """
from goarena.agents import RandomAgent


def make_agent():
    bot = RandomAgent()
    bot.API_VERSION = 99
    return bot
"""

RANDOM = str(Path(__file__).parents[2] / "bots" / "random_bot.py")


def play(*args, cwd):
    return subprocess.run(
        [sys.executable, "-m", "goarena.cli", "play", *args],
        capture_output=True,
        text=True,
        check=False,
        cwd=cwd,
    )


def test_two_random_bots_print_json_and_write_sgf(tmp_path):
    output = play(RANDOM, RANDOM, "--json", "--seed", "3", cwd=tmp_path)
    assert output.returncode == 0, output.stderr
    result = json.loads(output.stdout)
    assert result["winner"] in ("black", "white")
    assert result["reason"] in ("score", "move_limit")
    assert set(result["score"]) == {"black", "white"}
    assert (tmp_path / result["sgf"]).exists()


def test_same_seed_gives_the_same_game(tmp_path):
    games = [play(RANDOM, RANDOM, "--seed", "5", "--json", cwd=tmp_path) for _ in range(2)]
    first, second = (json.loads(game.stdout) for game in games)
    assert (tmp_path / first["sgf"]).read_text() == (tmp_path / second["sgf"]).read_text()


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("", "no make_agent"),
        (OLD_BOT, "API_VERSION is 99"),
        ("raise ImportError('nope')\n", "nope"),
    ],
)
def test_bad_bot_file_exits_2_with_a_message(tmp_path, source, message):
    bot = tmp_path / "bad.py"
    bot.write_text(source)
    with pytest.raises(BotLoadError, match=message):
        load_agent(bot)
    output = play(str(bot), RANDOM, cwd=tmp_path)
    assert output.returncode == 2
    assert message in output.stderr
