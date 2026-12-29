# Architecture

Trace the path from a bot decision to a saved game.

## Engine

engine.py applies the rules. GameState.play() produces the next board state.

## Runner

The match runner requests a move, supervises play and records the result. The tournament runner coordinates matches and collects results.

## Interfaces

The terminal, web board and training environment all use the same underlying rules.
