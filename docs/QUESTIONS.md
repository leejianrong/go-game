# Decision register

Status: FORK (asked user) | ASSUMED (default, revisit if wrong) | DEFERRED

## Forks (round 1, pending)
| ID | Question | Recommendation | Status |
|---|---|---|---|
| F1 | Implementation language | Python core | FORK |
| F2 | How bots plug in (in-process class vs subprocess/GTP) and isolation | Python `Agent` interface, run in subprocess with per-move timeout; GTP adapter later | FORK |
| F3 | RL env API shape | Gymnasium single-agent env with injectable opponent; engine has no gym dependency | FORK |
| F4 | Visualization / human play surface | Local web UI (FastAPI + browser canvas) | FORK |
| F5 | Milestone scope: do we ship a trained RL reference agent? | No; ship env + random + MCTS baselines, user trains | FORK |
| F6 | Tournament format and rating | Round robin, both colours, Elo/Bradley-Terry, SGF per game | FORK |

## Assumed
| ID | Category | Default | Why / cost if wrong |
|---|---|---|---|
| A1 | Rules | Chinese area scoring, positional superko, komi 7.5, suicide illegal, game ends on two passes or move cap | No draws, simple RL reward. Rules live in one module; swappable |
| A2 | Board size | 9x9 default, configurable 5..19 | 9x9 is tractable for RL and minimax |
| A3 | Identity | Move = (row, col) or PASS; game = SGF-serialisable move list; bots have a name+version id | Stable across export/replay |
| A4 | Storage | Games as SGF files in `runs/`, tournament results as JSON/CSV; human-diffable | No DB needed |
| A5 | Concurrency | Single writer: engine is the only mutator; illegal move = forfeit in tournaments, exception in env | No shared state |
| A6 | Interfaces | One engine, three surfaces (Gym env, CLI, web UI) sharing one `Game.play()` write path; CLI has `--json` and exit codes | One write path |
| A7 | Failure | Bot timeout/crash/illegal move = loss, logged in game record | Tournaments must finish |
| A8 | Deps | numpy, gymnasium (MIT), FastAPI+uvicorn (MIT/BSD); all offline | No network needed |
| A9 | Runtime | Local machine, `uv`/venv, Python 3.10+ (3.10.12 present) | |
| A10 | Success | Engine passes known-position tests (captures, ko, superko, scoring); 1000 random games without crash; 9x9 random playout >= 2k moves/s; tournament reproducible with seed | Checkable |
| A11 | Security | Friends' bots are trusted-ish; subprocess + timeout is containment for hangs, not a sandbox. No secrets | Revisit if public submissions |
| A12 | Versioning | Agent interface has `API_VERSION`; SGF is the stable game format | |

## Deferred
- Remote/online tournament, bot upload service
- Non-Python bots beyond GTP adapter
- 19x19 performance tuning (numba/Rust)
- Self-play training infrastructure
