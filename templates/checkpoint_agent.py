"""Play your trained policy. Copy this file into bots/ and fill in load_policy().

The policy sees the same observation as the goarena/Go-v0 environment and returns one score per
action (size*size points, then pass). Illegal actions are masked before the best one is picked.
"""

from pathlib import Path

import numpy as np

from goarena.agents import Agent
from goarena.env import observe

# Point this at your model. Checkpoint files are git-ignored (*.pt, *.ckpt).
CHECKPOINT = Path(__file__).with_name("model.ckpt")


def load_policy(path: Path, board_size: int):
    """Return policy(observation) -> scores for this board size.

    Replace the body with your framework, for example:

        model = torch.load(path, weights_only=False).eval()
        def policy(observation):
            with torch.no_grad():
                board = torch.from_numpy(observation["board"])[None]
                return model(board)[0].numpy()
        return policy
    """
    # Stand-in until you have a model: prefer the centre, and never prefer passing.
    row, col = np.indices((board_size, board_size))
    center = (board_size - 1) / 2
    scores = np.append(-np.hypot(row - center, col - center), -board_size * 2.0)
    return lambda observation: scores


class CheckpointAgent(Agent):
    name = "checkpoint"

    def __init__(self, checkpoint: Path = CHECKPOINT):
        self.checkpoint = checkpoint

    def reset(self, board_size: int, color: int, komi: float) -> None:
        self.color = color
        self.policy = load_policy(self.checkpoint, board_size)

    def select_move(self, state, time_limit=None) -> int:
        observation = observe(state, self.color)
        scores = np.asarray(self.policy(observation), dtype=np.float64)
        scores = np.where(observation["action_mask"], scores, -np.inf)
        return int(np.argmax(scores))


def make_agent():
    return CheckpointAgent()
