# ADR-0006: Tournaments are round robin on one board size, both colours, rated with Bradley-Terry/Elo

- Status: Accepted
- Date: 2026-12-22
- Deciders: project owner (F6)

## Context
A handful of bots from the owner and friends; black has first-move advantage so colour balance matters.

## Decision
Every ordered pair plays N games (default 2 per colour), fixed seed, same board size and komi. Per-move time limit (default 5s). Output: `results.json`, `standings.csv` (Bradley-Terry rating, Elo-scaled, plus W/L and win matrix) and one SGF per game with result and loss reason in the SGF comment. Same seed and same deterministic bots reproduce the same results.

## Alternatives considered
| Option | Why not |
|--------|---------|
| Swiss / knockout | Noisy with few entrants |
| Total game clock | More interface plumbing; revisit if per-move limits feel wrong |

## Consequences
Cost is O(n^2) games, fine for under ~10 bots. Rating needs enough games per pair to separate close bots; the report shows game counts so thin evidence is visible.
