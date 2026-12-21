# ADR-0001: The engine and all surfaces are written in Python

- Status: Accepted
- Date: 2026-12-22
- Deciders: project owner (F1)

## Context
RL training (Gymnasium, PyTorch, stable-baselines3) is Python. The people writing bots (owner and friends) will most likely write Python. Default board is 9x9, where a numpy engine is adequate.

## Decision
Core engine, env, runners, CLI and web backend are Python 3.10+ with numpy. The engine is a plain library with no dependency on gymnasium, FastAPI or any bot, and sits behind a small interface (`GameState.play`, `legal_moves`, `score`) so it can be replaced by a faster implementation later.

## Alternatives considered
| Option | Why not |
|--------|---------|
| Go or Rust core with Python bindings | Faster, but build/packaging cost on every user and a higher bar for friends writing bots |

## Consequences
Easy to extend and train against. Pure Python caps MCTS throughput; 19x19 heavy search will need a native engine later, which the interface keeps possible. Requirement: perf test in V1 sets a floor (2,000 random moves/s on 9x9).
