# ADR-0003: RL environment is a single-agent Gymnasium env with an injected opponent

- Status: Accepted
- Date: 2026-12-22
- Deciders: project owner (F3)

## Context
The owner wants to train RL agents and later play the trained agent. Most RL libraries target single-agent Gymnasium.

## Decision
`GoEnv(board_size=9, opponent=Agent|None, agent_color="black"|"white"|"random")`. The opponent moves inside `step`. Observation is a dict: `board` (float32 planes: own stones, opponent stones, last move, color to move) and `action_mask` (bool, N*N+1). Action is `Discrete(N*N+1)`. Reward is 0 until the end, then +1 win / -1 loss. Selecting a masked action raises `ValueError` by default (`illegal="loss"` option ends the episode as a loss). The engine stays gym-free; a PettingZoo wrapper is deferred.

## Alternatives considered
| Option | Why not |
|--------|---------|
| PettingZoo AEC first | Native self-play but fewer libraries work with it directly |

## Consequences
Self-play is done by passing a frozen checkpoint as the opponent. A trained policy becomes an `Agent` through a documented template, so the same file plays humans and tournaments.
