import subprocess
import sys

import pytest

from goarena.sgf import write_sgf

pytestmark = pytest.mark.integration


def show(path):
    return subprocess.run(
        [sys.executable, "-m", "goarena.cli", "show", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_show_prints_captured_position_and_result(tmp_path):
    path = tmp_path / "finished game.sgf"
    path.write_text(write_sgf([1, 0, 5, 25, 25], size=5), encoding="utf-8")

    output = show(path)
    assert output.returncode == 0
    assert "5 . X . . ." in output.stdout
    assert "4 X . . . ." in output.stdout
    assert "Area score: Black 25, White 7.5" in output.stdout
    assert "Recorded result: B+17.5" in output.stdout


def test_show_reports_invalid_input(tmp_path):
    path = tmp_path / "illegal.sgf"
    path.write_text("(;SZ[5];B[aa];W[aa])", encoding="utf-8")

    output = show(path)
    assert output.returncode == 2
    assert output.stdout == ""
    assert "Move 2: Point is occupied" in output.stderr
