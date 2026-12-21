# go-game: Plan

Status: agreed · Milestone: MVP

## Problem

There is no single place where one can watch Go games, train an RL agent against a correct rules engine, play the resulting bot as a human, and pit hand-written algorithms (minimax, MCTS, RL) against each other. Existing Go software either targets humans only or is a heavy research stack that is hard for friends to write a quick bot against.

The owner and friends want to develop bots independently and hold a tournament to see whose is best.

## Solution

One Python rules engine with four ways to use it: a browser board to watch, replay and play on; a Gymnasium environment to train on; a match runner that plays any two bots; and a tournament runner that ranks a folder of bots. A bot is one Python file exposing one interface. The same bot file works for training opponents, human play and the tournament.

## Users and actors

1. **Bot author** (owner, friends): writes and runs bots. Primary.
2. **Human player**: plays a bot in the browser. Usually the owner against a trained bot.
3. **RL training code**: a Gymnasium client.
4. **Tournament organiser** (owner): runs a round robin over a folder of bots.

Bot authors win over human convenience in any contract conflict: the Agent interface stays small and stable.

## Scope

**In this milestone.**
- Rules engine: captures, superko, suicide, area scoring, SGF read/write, 5x5 to 19x19, 9x9 default
- Agent interface, in-process and subprocess execution with timeouts
- Match runner and CLI (`--json`, exit codes)
- Local web UI: watch live, replay SGF, human vs bot
- Gymnasium env with injectable opponent and action mask
- Round-robin tournament with Bradley-Terry/Elo, win matrix, SGF per game
- Baselines: random, MCTS, minimax; checkpoint-loading Agent template

**Out.**
- A trained or training-reference RL agent (ADR-0005): open-ended research
- Online or remote submission, authentication, multi-user hosting: local trusted use only
- Japanese rules, handicap stones, dead-stone negotiation: needs agreement logic bots do not have
- GTP adapter, PettingZoo wrapper, native/fast engine: deferred, interfaces leave room
- Time controls beyond a per-move limit

## Requirements

| ID | Requirement | Status |
|----|-------------|--------|
| R0 | Pit independently written bots against each other and rank them in a tournament | Core goal |
| R1 | Rules engine is correct (captures, superko, suicide, scoring) on a fixed rule set | Must-have |
| R2 | A bot is one file implementing one documented interface | Must-have |
| R3 | A bad bot (hang, crash, illegal move) loses cleanly and cannot stop a run | Must-have |
| R4 | Games can be seen: live and replayed, board rendered in the browser | Must-have |
| R5 | A human can play a bot, including one loaded from a trained checkpoint | Must-have |
| R6 | RL training through a standard Gymnasium env with an action mask | Must-have |
| R7 | Every game is saved as SGF; tournament results are reproducible from a seed | Must-have |
| R8 | CLI usable by scripts and agents: JSON output, meaningful exit codes | Nice-to-have |

## Shape

| Part | Mechanism | ADR |
|------|-----------|-----|
| S1 | `GameState`: immutable-style board (numpy int8), `play(move)` returns the next state or raises `IllegalMove`; Zobrist hash for superko; `legal_moves()`, `score()` | 0001, 0007 |
| S2 | `Agent` interface and loader (`make_agent()` in a file); `Move` is an int, `PASS = N*N` | 0002 |
| S3 | `Match`: runs two Agents through `GameState.play`, enforces time limit and legality, returns `Result` (winner, score, reason) and an SGF | 0002 |
| S4 | `Worker`: subprocess wrapper that hosts an Agent and talks JSON lines; `RemoteAgent` implements `Agent` over it | 0002 |
| S5 | Web backend: FastAPI + WebSocket; `HumanAgent` awaits a click; replays load SGF | 0004 |
| S6 | `GoEnv(gymnasium.Env)`: calls S1, opponent Agent moves inside `step` | 0003 |
| S7 | `Tournament`: schedules ordered pairs x games, runs S3 with S4, rates with Bradley-Terry, writes results | 0006 |
| S8 | Baseline agents and checkpoint template | 0005 |

## Affordances

**UI.**

| Affordance | Place | Wires to |
|------------|-------|----------|
| Board with stones, last move marker, captures, score | Game page | S5 |
| Click an intersection, Pass, Resign | Game page (human mode) | S5 → `HumanAgent` |
| Pick two bots, board size, start | Match page | S5 → S3 |
| Move slider, play/pause | Replay page | S5 SGF load |
| Standings table and win matrix, click a game to replay | Tournament page | S7 results |

**Non-UI.**

| Affordance | Kind | Wires to |
|------------|------|----------|
| `goarena play <agentA> <agentB> [--json] [--isolate]` | CLI | S3, S4 |
| `goarena tournament <dir> --games N --seed S --out runs/` | CLI | S7 |
| `goarena serve` | CLI | S5 |
| `goarena show <file.sgf>` | CLI (ASCII board) | S1 |
| `GoEnv` | Python class | S6 |
| `runs/<id>/` (SGFs, `results.json`, `standings.csv`) | Files | S7 |

## Implementation decisions

- **Identity.** A point is `row*N+col`; pass is `N*N`; games serialise to SGF. Bots are identified by `name` + `version` from the Agent.
- **One write path.** Every surface advances a game only through `GameState.play`. Nothing else mutates a board.
- **Engine contract.** `play` is pure: it returns a new state. Cheap enough because 9x9 is small; copy-on-write if profiling demands.
- **Agent contract.** `select_move(state, time_limit)` receives a read-only `GameState`. Bots may keep their own state between calls. `API_VERSION` is checked at load.
- **Worker protocol.** JSON lines on stdin/stdout, one request/response per move; stderr is captured into the game log, never the protocol. Worker is started once per bot per game.
- **Failure policy.** Illegal move, timeout, crash, bad output = loss with `reason` recorded. In the Gym env an illegal action raises by default.
- **Env observation.** `board`: float32 (4, N, N) = own, opponent, last move, color-to-move; `action_mask`: bool (N*N+1).
- **Rating.** Bradley-Terry fit over all games, reported on an Elo scale, with games-played counts per pair. Draws impossible (komi 7.5).
- **Security.** Bots are trusted code. Web server binds 127.0.0.1. No secrets are stored or logged; checkpoint files are git-ignored.
- **Versioning.** `API_VERSION` on Agent; SGF is the stable game format; `results.json` carries a `schema_version`.

## Testing approach

Test through the highest seam available: a scripted position or full game against `GameState`, a Match between scripted bots, a Tournament over fake bots with a fixed seed. Assert external behaviour (board after a move, winner, SGF text, exit code), not internals. Rule tests use known positions written as ASCII diagrams. Determinism is a test: same seed, same standings. Gate: `pytest`, `ruff check`, CI on 3.10 and 3.12. See SLICES.md for per-slice plans.

## Assumed defaults

| ID | Assumed | Cost if wrong |
|----|---------|---------------|
| A1 / ADR-0007 | Chinese area scoring, positional superko, komi 7.5 | Low: rules are one module; re-running tournaments is cheap |
| A2 | 9x9 default | Low: board size is a parameter |
| A7 | numpy, gymnasium, FastAPI, uvicorn at runtime; pytest, ruff, Playwright (browser tests) for dev | Low |
| A8 | 2,000 random moves/s floor on 9x9 | Medium: if missed, MCTS baseline is weak and a native engine is needed sooner |
| A9 | Local only, bots shared as files | Low until online submission is wanted |

Full register: [QUESTIONS.md](QUESTIONS.md).

## Open risks

- **Python engine speed** limits MCTS and RL throughput. V1 measures it first.
- **Random bots may not terminate** under area scoring without eye-filling rules. Mitigated by the move cap; confirmed in V1.
- **Rule disagreement** among friends: fix the rule set before the first tournament (V7).
- **Superko cost**: Zobrist history set per game; validated in V1.
- **RL strength** is not guaranteed by this plan (ADR-0005).
