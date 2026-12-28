import json
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from goarena.agents import BotLoadError, load_agent
from goarena.match import play_match
from goarena.remote import RemoteAgent

pytestmark = pytest.mark.integration

RANDOM = Path(__file__).parents[2] / "bots" / "random_bot.py"


# A bot that scribbles on the reply pipe itself, whichever descriptor that is.
WRITE_TO_EVERY_PIPE = """
for fd in range(3, 10):
    try:
        os.write(fd, b"junk\\n")
    except OSError:
        pass
time.sleep(60)
"""


def bot(tmp_path, body, name="bad"):
    path = tmp_path / f"{name}.py"
    source = """
import os, subprocess, sys, time
from goarena.agents import RandomAgent

class Bot(RandomAgent):
    def select_move(self, state, time_limit=None):
{body}

def make_agent():
    return Bot()
"""
    path.write_text(source.format(body=textwrap.indent(textwrap.dedent(body), " " * 8)))
    return path


def play_isolated(black, white, **options):
    agents = [RemoteAgent(black), RemoteAgent(white)]
    try:
        return play_match(*agents, **options), [agent.close() for agent in agents]
    finally:
        for agent in agents:
            agent.close()


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        ("time.sleep(60)", "timeout"),
        ("os._exit(3)", "crash"),
        ("raise RuntimeError('boom')", "crash"),
        ("return 'banana'", "bad_output"),
        (WRITE_TO_EVERY_PIPE, "bad_output"),
        ("return 999", "illegal_move"),
    ],
)
def test_a_broken_bot_loses_with_the_reason(tmp_path, body, reason):
    started = time.monotonic()
    result, _ = play_isolated(bot(tmp_path, body), RANDOM, size=5, time_limit=1)
    assert (result.winner, result.reason) == ("white", reason), result.detail
    assert time.monotonic() - started < 1 + 1 + 3  # limit, the spare second, process startup


def test_a_timeout_also_stops_processes_the_bot_started(tmp_path):
    pid_file = tmp_path / "pid"
    body = f"""
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    open({str(pid_file)!r}, "w").write(str(child.pid))
    time.sleep(60)
    """
    play_isolated(bot(tmp_path, body), RANDOM, size=5, time_limit=1)
    status = Path(f"/proc/{pid_file.read_text()}/status")
    deadline = time.monotonic() + 5
    # Gone, or a zombie waiting for its new parent to collect it.
    while status.exists() and "State:\tZ" not in status.read_text():
        assert time.monotonic() < deadline
        time.sleep(0.05)


def test_printing_cannot_corrupt_the_protocol_and_is_logged(tmp_path):
    body = """
    print("thinking", flush=True)
    os.write(1, b"raw\\n")
    return super().select_move(state)
    """
    result, logs = play_isolated(bot(tmp_path, body), RANDOM, size=5, seed=1)
    assert result.reason in ("score", "move_limit")
    assert "thinking" in logs[0] and "raw" in logs[0]


def test_isolated_and_in_process_games_are_identical():
    expected = play_match(load_agent(RANDOM), load_agent(RANDOM), size=5, seed=11)
    actual, _ = play_isolated(RANDOM, RANDOM, size=5, seed=11)
    assert actual.moves == expected.moves


def test_a_bot_that_cannot_load_is_reported(tmp_path):
    path = tmp_path / "broken.py"
    path.write_text("raise ImportError('nope')")
    with pytest.raises(BotLoadError, match="nope"):
        RemoteAgent(path)


def test_cli_isolate_exits_0_when_a_bot_crashes(tmp_path):
    path = bot(tmp_path, "print('bye')\nos._exit(1)")
    output = subprocess.run(
        [
            sys.executable,
            "-m",
            "goarena.cli",
            "play",
            str(path),
            str(RANDOM),
            "--isolate",
            "--json",
        ],
        capture_output=True,
        check=False,
        text=True,
        cwd=tmp_path,
    )
    assert output.returncode == 0, output.stderr
    result = json.loads(output.stdout)
    assert result["reason"] == "crash"
    assert "bye" in (tmp_path / result["sgf"]).with_suffix(".log").read_text()


def test_workers_exit_when_the_runner_is_killed(tmp_path):
    pid_file = tmp_path / "pid"
    body = f"""
    open({str(pid_file)!r}, "w").write(str(os.getpid()))
    time.sleep(60)
    """
    path = bot(tmp_path, body)
    runner = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "goarena.cli",
            "play",
            str(path),
            str(path),
            "--isolate",
            "--time-limit",
            "60",
        ],
        cwd=tmp_path,
    )
    deadline = time.monotonic() + 20
    while not (pid_file.exists() and pid_file.read_text()):
        assert time.monotonic() < deadline
        time.sleep(0.05)
    runner.kill()
    runner.wait()
    status = Path(f"/proc/{pid_file.read_text()}/status")
    deadline = time.monotonic() + 5
    while status.exists() and "State:\tZ" not in status.read_text():
        assert time.monotonic() < deadline, "the worker outlived the runner"
        time.sleep(0.05)


def test_a_very_long_exception_is_still_a_crash(tmp_path):
    result, _ = play_isolated(bot(tmp_path, "raise RuntimeError('x' * 100_000)"), RANDOM, size=5)
    assert result.reason == "crash"
