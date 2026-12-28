import csv
import json
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from goarena.tournament import run_tournament
from goarena.web.server import create_app

pytestmark = pytest.mark.integration

# On 5x5 with komi 7.5: the strong bot fills the board, the weak bot only passes.
STRONG = """
from goarena.agents import RandomAgent

def make_agent():
    return RandomAgent()
"""
WEAK = """
from goarena.agents import Agent

class Passes(Agent):
    def select_move(self, state, time_limit=None):
        return state.pass_move

def make_agent():
    return Passes()
"""
# Resigns at once, so it is strictly below the passer.
WORST = """
from goarena.agents import Agent, Resign

class GivesUp(Agent):
    def select_move(self, state, time_limit=None):
        raise Resign

def make_agent():
    return GivesUp()
"""
HANGS = """
import time
from goarena.agents import Agent

class Hangs(Agent):
    def select_move(self, state, time_limit=None):
        time.sleep(60)

def make_agent():
    return Hangs()
"""


def folder(tmp_path, **bots):
    path = tmp_path / "bots"
    path.mkdir()
    for name, source in bots.items():
        (path / f"{name}.py").write_text(source)
    return path


def test_dominance_order_colour_balance_outputs_and_determinism(tmp_path):
    bots = folder(tmp_path, strong=STRONG, weak=WEAK, worst=WORST)
    report = run_tournament(bots, tmp_path / "runs" / "one", games=2, size=5, seed=4)
    run_tournament(bots, tmp_path / "runs" / "two", games=2, size=5, seed=4, jobs=3)

    assert [row["bot"] for row in report["standings"]] == ["strong", "weak", "worst"]
    pairs = [(g["black"], g["white"]) for g in report["games"]]
    assert len(pairs) == 12 and all(pairs.count(pair) == 2 for pair in pairs)
    one, two = (tmp_path / "runs" / run for run in ("one", "two"))
    for name in ("results.json", "standings.csv"):
        assert (one / name).read_bytes() == (two / name).read_bytes()

    saved = json.loads((one / "results.json").read_text())
    assert saved == report and saved["schema_version"] == 1
    assert set(saved) == {
        "schema_version",
        "rules",
        "seed",
        "games_per_colour",
        "standings",
        "wins",
        "games",
    }
    with (one / "standings.csv").open() as file:
        assert [row["bot"] for row in csv.DictReader(file)] == ["strong", "weak", "worst"]
    assert all((one / game["file"]).exists() for game in saved["games"])

    client = TestClient(create_app(bots=bots, runs=tmp_path / "runs"))
    assert sorted(client.get("/api/tournaments").json()) == ["one", "two"]
    assert client.get("/api/tournaments/one").json() == saved
    assert client.get(f"/api/games/one/{saved['games'][0]['file']}").status_code == 200
    assert client.get("/api/tournaments/nope").status_code == 404


def test_a_hanging_bot_ranks_last_and_the_run_finishes(tmp_path):
    bots = folder(tmp_path, strong=STRONG, weak=WEAK, hangs=HANGS)
    report = run_tournament(bots, tmp_path / "out", games=1, size=5, time_limit=0.5)
    assert report["standings"][-1]["bot"] == "hangs"
    lost = [g for g in report["games"] if "hangs" in (g["black"], g["white"])]
    assert len(lost) == 4
    assert all(g["winner_bot"] != "hangs" and g["reason"] == "timeout" for g in lost)


def test_a_bot_that_cannot_load_forfeits_its_games(tmp_path):
    bots = folder(tmp_path, strong=STRONG, broken="raise ImportError('nope')")
    report = run_tournament(bots, tmp_path / "out", games=1, size=5)
    assert [(g["winner_bot"], g["reason"]) for g in report["games"]] == [
        ("strong", "load_failed")
    ] * 2


def test_cli_prints_the_table_and_needs_two_bots(tmp_path):
    bots = folder(tmp_path, strong=STRONG, weak=WEAK)

    def goarena(path):
        return subprocess.run(
            [sys.executable, "-m", "goarena.cli", "tournament", str(path), "--size", "5"],
            capture_output=True,
            check=False,
            text=True,
            cwd=tmp_path,
        )

    output = goarena(bots)
    assert output.returncode == 0, output.stderr
    assert " 1. strong" in output.stdout and "komi 7.5" in output.stdout
    assert goarena(tmp_path).returncode == 2
