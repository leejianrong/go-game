# Game flows

Follow a live match through workers, moves and replay.

## Run

A match can ask a bot for a move in the same process or use a worker. A worker can be stopped if it fails to respond.

## Record

The match runner saves the moves to an SGF file.

## Replay

The reader follows the first game’s main line and applies each move through the same rules engine.
