# Getting started

Run two of the included bots on a 9×9 board, then replay their game in a browser.
You’ll need Git, Python 3.10 or newer, and [uv](https://docs.astral.sh/uv/getting-started/installation/).
The commands work in PowerShell and Unix-like shells.

## Get the project

If you already have a copy, open a terminal in the `go-game` folder and skip
the first two commands. `uv sync --locked` sets up a project environment using
the versions recorded in the repository.

```sh
git clone https://github.com/leejianrong/go-game.git
cd go-game
uv sync --locked
```

## Run a game

From the `go-game` folder, run the random bot as both Black and White. The
seed makes this matchup repeatable.

```sh
uv run goarena play bots/random_bot.py bots/random_bot.py --seed 1 --out runs/quick-start
```

The terminal shows the final board, the score, and the winner. The `Saved` line
gives you the path to the SGF, a Go game record. On the first run, that path is
`runs/quick-start/random_bot-vs-random_bot-1.sgf`. Further runs get new numbers.

## Replay the game

```sh
uv run goarena serve
```

Open the address printed in the terminal. Select **Replay**, then **Open SGF
file** and choose the file from the `Saved` line. Use the slider to move through
the game. When you finish, press **Ctrl+C** in the terminal to stop the game board.
