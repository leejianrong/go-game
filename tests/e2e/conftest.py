import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parents[2]


@pytest.fixture
def server(tmp_path):
    """A real goarena server on a free port, offering the random bot and the template."""
    bots = tmp_path / "server-bots"
    bots.mkdir()
    shutil.copy(ROOT / "bots" / "random_bot.py", bots)
    shutil.copy(ROOT / "templates" / "checkpoint_agent.py", bots)
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "goarena.cli",
            "serve",
            "--port",
            "0",
            "--bots",
            str(bots),
            "--runs",
            str(tmp_path),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        yield process.stdout.readline().split()[-1]
    finally:
        process.terminate()
        process.wait(timeout=10)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def page(browser):
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield page
    page.close()
    assert not errors
