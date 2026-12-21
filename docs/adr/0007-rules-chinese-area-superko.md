# ADR-0007: Rules are Chinese area scoring, positional superko, komi 7.5, suicide illegal

- Status: Accepted
- Date: 2026-12-22
- Deciders: Claude (assumed A1), accepted by owner with the plan

## Context
RL reward and tournaments need unambiguous results and no draws. Rules must be fixed before the first tournament so scores are comparable.

## Decision
Area scoring (stones + surrounded empty territory), komi 7.5 so no ties, positional superko via Zobrist hash, suicide illegal, game ends on two consecutive passes or a move cap of 4*N*N (scored as-is). Rules live in one module with a `Rules` value object so a variant can be added without touching callers.

## Alternatives considered
| Option | Why not |
|--------|---------|
| Japanese territory scoring | Needs dead-stone agreement; unsuitable for bot-vs-bot |
| Simple ko only | Allows long cycles that stall tournaments |

## Consequences
Bots are not required to understand dead stones; random bots must be able to finish (they fill their own eyes), so the move cap exists. Players used to Japanese rules may see different scores.
