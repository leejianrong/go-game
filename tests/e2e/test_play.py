import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.e2e


def start(page, server):
    page.goto(f"{server}/#play")
    page.click("text=Start game")
    expect(page.locator("#pass")).to_be_enabled()


def test_clicking_places_a_stone_and_the_bot_replies(server, page):
    start(page, server)
    page.click("#board [data-point='40']")
    expect(page.locator("#counter")).to_contain_text("Move 2")
    board = page.locator("#board").get_attribute("data-board")
    assert board[40] == "X" and board.count("O") == 1

    page.click("#board [data-point='40']")
    expect(page.locator("#status")).to_contain_text("occupied")
    expect(page.locator("#board")).to_have_attribute("data-board", board)


def test_keyboard_play_and_resigning(server, page):
    start(page, server)
    page.focus("#board [data-point='40']")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("Enter")
    expect(page.locator("#counter")).to_contain_text("Move 2")
    assert page.locator("#board").get_attribute("data-board")[41] == "X"
    page.click("#resign")
    expect(page.locator("#status")).to_have_text("White (random) wins by resignation")


def test_a_refused_game_leaves_no_old_board_to_click(server, page, browser):
    start(page, server)
    page.click("#board [data-point='40']")
    expect(page.locator("#counter")).to_contain_text("Move 2")
    page.click("text=Watch")

    other = browser.new_page()
    start(other, server)  # takes the one human seat
    page.click("nav >> text=Play")
    page.click("text=Start game")
    expect(page.locator("#status")).to_contain_text("another tab")
    expect(page.locator("#board .target")).to_have_count(0)
    expect(page.locator("#turn-actions")).to_be_hidden()
    other.close()
