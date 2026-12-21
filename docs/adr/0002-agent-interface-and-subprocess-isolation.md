# ADR-0002: Bots implement one Python Agent interface and run in subprocesses in tournaments

- Status: Accepted
- Date: 2026-12-22
- Deciders: project owner (F2)

## Context
Bots will be written by several people and must compete without one bot able to stall or crash a run. Non-Python bots and GNU Go would be nice later.

## Decision
- A bot is a Python file exposing `make_agent() -> Agent`. `Agent` has `name`, `version`, `API_VERSION`, `reset(board_size, color, komi)` and `select_move(state, time_limit) -> Move`.
- `Move` is an int: `row*N+col`, with `PASS = N*N`. Resign is not a move; the runner handles it as a result.
- In-process execution is available for development, the web UI and the Gym env.
- Tournaments and `goarena match --isolate` run each bot in its own worker process speaking JSON lines on stdin/stdout. The process lives for the whole game. A move exceeding `time_limit`, a crash, or an illegal move ends the game as a loss for that bot, recorded in the result.
- A GTP adapter is a later slice behind the same interface.

## Alternatives considered
| Option | Why not |
|--------|---------|
| In-process only | One hung bot kills the tournament |
| GTP-first | Higher bar for a first bot; RL bots need a wrapper |

## Consequences
Subprocess isolation contains hangs and crashes. It is **not** a security sandbox: bots are trusted code. The Agent contract is versioned by `API_VERSION` so it can change without silently breaking friends' bots. Process startup costs ~0.1s per bot per game.
