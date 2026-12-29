# Agent API

Follow a move from a Python bot to the game engine.

## Factory

A bot file exposes make_agent(). The runner calls this function to create an Agent.

## GameState

The current state describes the board. GameState.play() returns the next position.

## Failure cases

An illegal move, a timeout or an exception can cost the bot the game.
