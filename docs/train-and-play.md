# Train a bot and play it

## 1. Train

`goarena/Go-v0` is a Gymnasium environment (`examples/random_policy.py` is a complete loop).

```python
import gymnasium as gym
import goarena.env  # registers goarena/Go-v0

env = gym.make("goarena/Go-v0", board_size=9, agent_color="random")
```

| Part | Meaning |
|------|---------|
| `observation["board"]` | float32 `(4, N, N)`: your stones, theirs, last move, all ones if you are black |
| `observation["action_mask"]` | bool `(N*N+1,)`: legal actions; the last one is pass |
| reward | +1 win, -1 loss, at the end only |
| `opponent=` | any `Agent`; the random bot by default. Pass an old checkpoint to self-play |

goarena does not ship a trainer or depend on any ML framework. Use what you like.

## 2. Wrap your checkpoint as a bot

Copy `templates/checkpoint_agent.py` to `bots/my_model.py`, then replace the body of
`load_policy()` so it loads your file and returns `policy(observation) -> N*N+1 scores`. The
template masks illegal moves and picks the highest score. Until you edit it, it prefers the
centre.

Your framework has to be installed in the same environment: `uv pip install torch`.

## 3. Play it

```bash
uv run goarena serve     # Play tab, choose my_model
uv run python scripts/strength.py bots/my_model.py bots/mcts_bot.py --games 20
```
