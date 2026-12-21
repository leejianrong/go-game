# ADR-0005: No trained or training-reference RL agent in this milestone

- Status: Accepted
- Date: 2026-12-22
- Deciders: project owner (F5)

## Context
Whether training on 9x9 yields a strong agent is a research question, and a trainer pulls in PyTorch.

## Decision
Ship the env, a random bot, an MCTS baseline, a minimax baseline and a documented checkpoint-loading Agent template (framework-agnostic). The owner trains their own agents. PyTorch is not a project dependency.

## Alternatives considered
| Option | Why not |
|--------|---------|
| Reference PPO/self-play trainer | Heavy dependency and open-ended research risk; would need a time-boxed spike first |

## Consequences
The project guarantees a correct, fast-enough environment, not a strong RL result. Revisit once V5 is used in anger.
