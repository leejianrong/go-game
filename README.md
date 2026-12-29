# go-game

[![ci](https://github.com/leejianrong/go-game/actions/workflows/ci.yml/badge.svg)](https://github.com/leejianrong/go-game/actions/workflows/ci.yml)

A Go (the board game) arena for bots you write. One rules engine to watch games, train RL agents,
play a bot you trained, and rank everyone's algorithms in a tournament. It comes with random,
Monte Carlo tree search and minimax bots to beat.

> **Status: pre-alpha.** Everything in the diagram works. The rules and interfaces may still
> change. See the [board](https://github.com/users/leejianrong/projects/2) and
> [slices](docs/SLICES.md).

```mermaid
flowchart LR
    E[Go engine<br/>rules, superko, scoring, SGF]:::built
    B[Bots<br/>random, MCTS, minimax, yours] --> M[Match runner]
    M --> E
    G[Gymnasium env] --> E
    W[Web board<br/>watch, replay, play] --> E
    T[Tournament runner<br/>round robin, Elo] --> M
    class M,B,W,G,T built
    classDef built fill:#dcefe9,stroke:#0e6b58
```

## Quick start

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/leejianrong/go-game && cd go-game
make install
uv run goarena play bots/random_bot.py bots/random_bot.py --seed 1
```

Two random bots play a 9x9 game and save it as SGF (`X` black, `O` white):

```
  A B C D E F G H J
9 . X . X . X . X .
8 X X X . X . X . X
7 . X X X X X X X X
6 X X . X . X . X .
5 X . X . X X X X X
4 X X X X X O X O O
3 . X . X X O O O .
2 X X X O O . O O O
1 . X O O . O . O .
107 moves. Black 61, White 27.5. Black wins (score)
Saved runs/random_bot-vs-random_bot-1.sgf (seed 1)
```

Replay any saved game, check engine speed, or open the web board:

```bash
uv run goarena show runs/random_bot-vs-random_bot-1.sgf    # final board, area score and recorded result
make bench                      # random playouts on 9x9, over 10k moves/s on the dev machine
make serve                      # web board; prints its URL, Ctrl+C stops it
```

## Watch, play and replay in the browser

```bash
uv run goarena serve    # prints the URL, http://127.0.0.1:8000 if that port is free
```

![MCTS beating the random bot on a 7x7 board in the web board](docs/img/watch.png)

Watch two bot files from `bots/` play, play one yourself (click a point, or arrow keys and
Enter), then scrub through any saved game. Bot files
run as normal Python on your machine, so only add ones you trust.

## Write a bot

A bot is one Python file with a `make_agent()` function:

```python
import random

from goarena.agents import Agent


class MyBot(Agent):
    name = "my-bot"

    def select_move(self, state, time_limit=None):
        return random.choice(state.legal_moves())  # row*size+col, or state.pass_move


def make_agent():
    return MyBot()
```

```bash
uv run goarena play my_bot.py bots/mcts_bot.py --json
```

More in [Write your first bot](docs/write-your-first-bot.md).

An illegal move, an exception or a move slower than `--time-limit` (default 5s) loses the game.
Add `--isolate` to run each bot in its own process: then a hang or a hard crash also just loses,
and anything the bot prints is saved in a `.log` beside the game. This contains mistakes, not
malice: a bot file can still do anything your user account can.

## Run a tournament

Put your bot files in one folder, then:

```bash
uv run goarena tournament bots --games 2 --seed 1
```

Every pair plays both colours, each bot in its own process. Results, ratings and every game's SGF
go to `runs/tournament-<n>/` ([format](docs/tournament-results.md)); `goarena serve` shows the
standings and head-to-head table and replays any game.

## Train an RL agent

```python
import gymnasium as gym
import goarena.env  # registers goarena/Go-v0

env = gym.make("goarena/Go-v0", board_size=9, agent_color="random")
observation, info = env.reset(seed=0)
observation["board"]  # your stones, theirs, last move, are you black: (4, 9, 9)
observation["action_mask"]  # legal actions; 81 is pass
```

The opponent (random unless you pass `opponent=`) moves inside `step`. The reward is +1 or -1 at
the end of the game. `uv run python examples/random_policy.py` runs a full loop.
[Train a bot and play it](docs/train-and-play.md) covers turning a checkpoint into a bot.

## How it plays

- Chinese area scoring, positional superko, komi 7.5, suicide illegal, so there are no draws
- 9x9 by default, 5x5 to 19x19 supported
- Games are plain [SGF](https://www.red-bean.com/sgf/) files that any Go viewer can open

Why these choices: [docs/adr/](docs/adr/). Full plan: [docs/PLAN.md](docs/PLAN.md).

## Documentation preview

Run `make docs-serve` from the repository root and open the local address it prints.
See [Contributing](CONTRIBUTING.md#documentation) for the PowerShell commands and the
page source files.

## Contributing

Bug reports and ideas go in [issues](https://github.com/leejianrong/go-game/issues). To work on
the code, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE).
