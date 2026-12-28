import pytest
from playwright.sync_api import expect

from goarena.tournament import run_tournament

pytestmark = pytest.mark.e2e


def test_standings_matrix_and_replay_of_a_game(server, page, tmp_path):
    bots = tmp_path / "entrants"
    bots.mkdir()
    for name in ("alpha", "beta"):
        source = "from goarena.agents import RandomAgent\n\n\ndef make_agent():\n    return RandomAgent()\n"
        (bots / f"{name}.py").write_text(source)
    run_tournament(bots, tmp_path / "tournament-1", games=1, size=5)

    page.goto(f"{server}/#tournaments")
    expect(page.locator("#standings")).to_contain_text("alpha")
    page.click("#matrix button >> nth=0")
    expect(page.locator("#tournament-games button")).to_have_count(2)
    page.click("#tournament-games button >> nth=0")
    expect(page.locator("#board")).to_be_visible()
    page.click("#last")
    expect(page.locator("#status")).to_contain_text("Result")
