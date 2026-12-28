# go-game

[![ci](https://github.com/leejianrong/go-game/actions/workflows/ci.yml/badge.svg)](https://github.com/leejianrong/go-game/actions/workflows/ci.yml)

A Go (the board game) arena for bots you write. One rules engine to watch games, train RL agents,
play a bot you trained, and rank everyone's algorithms in a tournament.

> **Status: pre-alpha.** The rules engine, SGF files and a random bot work. The bot interface,
> web board, Gymnasium environment and tournament runner are planned. See the
> [board](https://github.com/users/leejianrong/projects/2) and [slices](docs/SLICES.md).

```mermaid
flowchart LR
    E[Go engine<br/>rules, superko, scoring, SGF]:::built
    B[Bots<br/>random, MCTS, minimax, RL] --> M[Match runner]
    M --> E
    G[Gymnasium env] --> E
    W[Web board<br/>watch, replay, play] --> E
    T[Tournament runner<br/>round robin, Elo] --> M
    classDef built fill:#dcefe9,stroke:#0e6b58
```

Green is built. Everything else is on the roadmap.

## Quick start

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/leejianrong/go-game && cd go-game
make install
uv run python -m goarena.demo --seed 1 --out game.sgf
```

Two random bots play a 9x9 game (`X` black, `O` white):

```
  A B C D E F G H J
9 . X X X O O O O .
8 X X X O O O . O O
7 X X X O O O O O O
6 . X O O O . O O O
5 X X X X O O O O O
4 X O O X O . O O O
3 X X O O O O . O .
2 . X X X X O O O O
1 X X X X X O O O .
96 moves. Black 30, White 58.5. White wins
Saved game.sgf
```

Replay any saved game, and check engine speed:

```bash
uv run goarena show game.sgf    # final board, area score and recorded result
make bench                      # random playouts on 9x9, over 10k moves/s on the dev machine
```

## How it plays

- Chinese area scoring, positional superko, komi 7.5, suicide illegal, so there are no draws
- 9x9 by default, 5x5 to 19x19 supported
- Games are plain [SGF](https://www.red-bean.com/sgf/) files that any Go viewer can open

Why these choices: [docs/adr/](docs/adr/). Full plan: [docs/PLAN.md](docs/PLAN.md).

## Contributing

Bug reports and ideas go in [issues](https://github.com/leejianrong/go-game/issues). To work on
the code, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE).
