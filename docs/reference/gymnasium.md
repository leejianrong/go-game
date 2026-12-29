# Gymnasium

Read observations, filter actions and interpret rewards.

## Environment

goarena/Go-v0 presents the match from a single agent’s perspective. The opponent responds inside step().

## Observations

Read the board and action mask together. The fourth board plane indicates whether the agent is Black.

## Actions

Filter out unavailable actions before sampling the next move. Check for the end of the episode before requesting another turn.
