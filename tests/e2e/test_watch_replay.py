import pytest
from playwright.sync_api import expect

from goarena.sgf import write_sgf

pytestmark = pytest.mark.e2e


def test_watching_a_match_shows_stones_and_a_final_score(server, page):
    page.goto(server)
    page.select_option("#speed", "60")
    page.select_option("select[name=size]", "5")
    page.click("text=Start match")
    expect(page.locator("#board .black-stone").first).to_be_visible()
    expect(page.locator("#status")).to_contain_text("wins", timeout=30_000)
    expect(page.locator("#player-black .area")).not_to_have_text("–")


def test_replaying_a_known_game_shows_its_final_board(server, page, tmp_path):
    (tmp_path / "known.sgf").write_text(write_sgf([1, 0, 5, 25, 25], size=5))
    page.goto(f"{server}/#replay")
    page.click("text=known")
    page.click("#last")
    expect(page.locator("#board")).to_have_attribute("data-board", ".X...X" + "." * 19)
    expect(page.locator("#counter")).to_have_text("Move 5 · pass")
