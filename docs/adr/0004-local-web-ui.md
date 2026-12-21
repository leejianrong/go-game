# ADR-0004: Local web UI for watching, replaying and human play

- Status: Accepted
- Date: 2026-12-22
- Deciders: project owner (F4)

## Context
Needs: see the board, play as a human against a trained bot, watch bot matches, replay tournament games. Development is under WSL.

## Decision
FastAPI + uvicorn backend, plain JS and canvas/SVG front end with no build step. The backend exposes the same `Game.play()` write path as CLI and runners; a human click is just a move from a `HumanAgent`. Live games stream over WebSocket; replays load SGF. A terminal ASCII board also ships for debugging.

## Alternatives considered
| Option | Why not |
|--------|---------|
| Terminal only | Poor for human play, no replay scrubbing |
| pygame | Awkward under WSL, not viewable remotely |

## Consequences
Adds a web dependency and a small front end. UI binds to 127.0.0.1 only; it is not an authenticated service.
