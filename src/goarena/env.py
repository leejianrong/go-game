"""Gymnasium environment (ADR-0003). Importing this module registers goarena/Go-v0."""

from typing import ClassVar

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from goarena.agents import Agent, RandomAgent, Resign
from goarena.cli import render_ascii
from goarena.engine import BLACK, WHITE, GameState, IllegalMove, Rules


class GoEnv(gym.Env):
    """You play one colour; the opponent moves inside step().

    The observation is {"board": planes, "action_mask": legal actions}. The planes are your
    stones, the opponent's stones, the last move, and all ones when you are black. Actions are
    points (row*size+col) and size*size to pass. Reward is +1 or -1 at the end, otherwise 0.
    """

    metadata: ClassVar[dict] = {"render_modes": ["ansi"], "render_fps": 4}

    def __init__(
        self,
        board_size: int = 9,
        opponent: Agent | None = None,
        agent_color: str = "black",
        komi: float = 7.5,
        illegal: str = "raise",
        render_mode: str | None = None,
    ):
        if agent_color not in ("black", "white", "random"):
            raise ValueError("agent_color must be 'black', 'white' or 'random'")
        if illegal not in ("raise", "loss"):
            raise ValueError("illegal must be 'raise' or 'loss'")
        self.board_size = board_size
        self.agent_color = agent_color
        self.illegal = illegal
        self.render_mode = render_mode
        self._opponent = opponent
        self._rules = Rules(komi=komi)
        self._new_state = GameState(size=board_size, rules=self._rules)
        actions = board_size * board_size + 1
        self.action_space = spaces.Discrete(actions)
        self.observation_space = spaces.Dict(
            {
                "board": spaces.Box(0, 1, (4, board_size, board_size), np.float32),
                "action_mask": spaces.Box(0, 1, (actions,), np.bool_),
            }
        )
        self.state = self._new_state
        self.color = BLACK
        self._done = True

    def reset(self, *, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        if self.agent_color == "random":
            self.color = BLACK if self.np_random.integers(2) == 0 else WHITE
        else:
            self.color = BLACK if self.agent_color == "black" else WHITE
        self.opponent = self._opponent or RandomAgent(int(self.np_random.integers(2**32)))
        self.opponent.reset(self.board_size, BLACK + WHITE - self.color, self._rules.komi)
        self.state = self._new_state
        self._done = False
        if self.color == WHITE:
            self._opponent_move()
        return self._observe(), {}

    def step(self, action):
        if self._done:
            raise RuntimeError("The episode is over; call reset()")
        try:
            self.state = self.state.play(action)
        except IllegalMove as error:
            if self.illegal == "raise":
                raise ValueError(f"Illegal action {action}: {error}") from error
            return self._end(-1.0)
        if not self.state.is_over:
            try:
                self._opponent_move()
            except Resign:
                return self._end(1.0)
        if not self.state.is_over:
            return self._observe(), 0.0, False, False, {}
        # White wins the ties a custom integer komi allows, as in match play.
        winner = self.state.score().winner or WHITE
        return self._end(1.0 if winner == self.color else -1.0)

    def render(self):
        return render_ascii(self.state) if self.render_mode == "ansi" else None

    def _opponent_move(self) -> None:
        self.state = self.state.play(self.opponent.select_move(self.state))

    def _end(self, reward: float):
        self._done = True
        return self._observe(), reward, True, False, {}

    def _observe(self) -> dict:
        return observe(self.state, self.color)


def action_mask(state: GameState) -> np.ndarray:
    """Which of the size*size+1 actions are legal."""
    mask = np.zeros(state.pass_move + 1, dtype=np.bool_)
    mask[state.legal_moves()] = True
    # A finished game has no legal moves; keep pass so samplers never see an empty mask.
    mask[state.pass_move] = True
    return mask


def observe(state: GameState, color: int) -> dict:
    """The observation of GoEnv for the player of the given color."""
    board = state.board
    planes = np.zeros((4, state.size, state.size), dtype=np.float32)
    planes[0] = board == color
    planes[1] = board == BLACK + WHITE - color
    last = state.last_move
    if last is not None and last != state.pass_move:
        planes[2].flat[last] = 1
    planes[3] = color == BLACK
    return {"board": planes, "action_mask": action_mask(state)}


gym.register(id="goarena/Go-v0", entry_point=GoEnv)
