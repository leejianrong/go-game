# Write your first bot

A bot is one Python file that defines `make_agent()`. Save this as `bots/greedy_bot.py`:

```python
from goarena.agents import Agent, sensible_moves


class Greedy(Agent):
    """Takes the move that captures most stones, else the first sensible point."""

    name = "greedy"

    def select_move(self, state, time_limit=None):
        moves = sensible_moves(state)
        if not moves:
            return state.pass_move
        opponent = 3 - state.to_move
        return min(moves, key=lambda move: (state.play(move).board == opponent).sum())


def make_agent():
    return Greedy()
```

```bash
uv run goarena play bots/greedy_bot.py bots/random_bot.py --isolate
uv run goarena serve                       # watch it, or play against it
uv run goarena tournament bots --seed 1    # rank everything in bots/
```

## The interface

| Member | What it is |
|--------|------------|
| `name`, `version` | shown in results |
| `API_VERSION` | set by the `Agent` base class; a mismatch is refused at load |
| `reset(board_size, color, komi)` | called before each game; `color` is 1 for black, 2 for white |
| `select_move(state, time_limit)` | return a move within `time_limit` seconds (may be `None`) |

A move is `row * size + col`, counting from the top left, or `state.pass_move`. From `state` you
can read `size`, `to_move`, `board` (read-only array: 0 empty, 1 black, 2 white), `last_move`,
`legal_moves()`, `score()`, and `play(move)`, which returns the next position without changing
this one. Raise `goarena.agents.Resign` to give up.

An illegal move, an exception or running out of time loses the game. For repeatable tournaments,
use the `random` module or numpy's global generator: the runner seeds both before `reset`.

## Bots that come with goarena

| File | Plays |
|------|-------|
| `bots/random_bot.py` | random legal moves, never filling its own eye |
| `bots/mcts_bot.py` | Monte Carlo tree search with RAVE, up to 2s a move |
| `bots/minimax_bot.py` | alpha-beta three moves deep; only sensible on small boards |
