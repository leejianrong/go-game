"""Monte Carlo tree search (UCT with RAVE) using random playouts."""

import random
import time
from math import log, sqrt

from goarena.agents import Agent, sensible_moves
from goarena.engine import BLACK, EMPTY, WHITE, GameState, _board_tables, _place, playout

EXPLORE = 0.2
RAVE_BIAS = 1e-3


class _Node:
    __slots__ = ("amaf_visits", "amaf_wins", "children", "untried", "visits", "wins")

    def __init__(self):
        self.visits = 0
        self.wins = 0.0  # for the player who moved into this node
        self.amaf_visits = 0
        self.amaf_wins = 0.0
        self.children: dict[int, _Node] = {}
        self.untried: list[int] | None = None

    def value(self) -> float:
        rate = self.wins / self.visits if self.visits else 0.5
        if not self.amaf_visits:
            return rate
        beta = self.amaf_visits / (
            self.visits + self.amaf_visits + RAVE_BIAS * self.visits * self.amaf_visits
        )
        return (1 - beta) * rate + beta * self.amaf_wins / self.amaf_visits


class MctsAgent(Agent):
    name = "mcts"

    def __init__(
        self, max_time: float = 2.0, max_playouts: int | None = None, seed: int | None = None
    ):
        self.max_time = max_time
        self.max_playouts = max_playouts
        self._seed = seed
        self._random = random.Random(seed)

    def reset(self, board_size: int, color: int, komi: float) -> None:
        if self._seed is None:
            self._random = random.Random(random.getrandbits(64))

    def select_move(self, state: GameState, time_limit: float | None = None) -> int:
        budget = self.max_time if time_limit is None else min(self.max_time, time_limit * 0.9)
        deadline = time.monotonic() + budget
        moves = sensible_moves(state)
        if not moves or self._should_pass(state):
            return state.pass_move

        root = _Node()
        root.untried = list(moves)
        self._random.shuffle(root.untried)
        count = 0
        while time.monotonic() < deadline and count != self.max_playouts:
            self._simulate(root, state)
            count += 1
        if not root.children:
            return self._random.choice(moves)
        return max(root.children, key=lambda move: root.children[move].visits)

    def _should_pass(self, state: GameState) -> bool:
        """Passing after a pass ends the game, so do it exactly when that wins."""
        if state.consecutive_passes == 0:
            return False
        score = state.score()
        return score.winner == state.to_move

    def _simulate(self, root: _Node, state: GameState) -> None:
        """One playout: walk the tree, add a node, play to the end, credit the path."""
        size = state.size
        neighbors, _ = _board_tables(size)
        board = bytearray(state.board.tobytes())
        color = state.to_move
        node = root
        path = [root]
        colors = []  # who played into path[i + 1]
        tree_moves = []
        while True:
            if node.untried is None:
                node.untried = [
                    point
                    for point, stone in enumerate(board)
                    if stone == EMPTY and any(board[a] != color for a in neighbors[point])
                ]
                self._random.shuffle(node.untried)
            child = None
            # Ko and superko are only enforced at the root; deeper nodes may search a retake that
            # the rules forbid. That can misjudge ko fights, never the legality of the move played.
            while node.untried and child is None:
                move = node.untried.pop()
                if _place(board, move, color, neighbors) is not None:
                    child = node.children[move] = _Node()
                    expanded = True
            if child is None:
                if not node.children:
                    break
                total = log(node.visits + 1)
                ranked = sorted(
                    node.children,
                    key=lambda m: (
                        node.children[m].value()
                        + EXPLORE * sqrt(total / (node.children[m].visits + 1))
                    ),
                    reverse=True,
                )
                for move in ranked:
                    if board[move] == EMPTY and _place(board, move, color, neighbors) is not None:
                        child = node.children[move]
                        break
                if child is None:
                    break
                expanded = False
            path.append(child)
            colors.append(color)
            tree_moves.append(move)
            node = child
            color = BLACK + WHITE - color
            if expanded:
                break

        played, (black, white) = playout(board, color, size, self._random)
        winner = BLACK if black > white + state.rules.komi else WHITE

        # Moves made below each node, first play of a point only, for the RAVE statistics.
        later: dict[tuple[int, int], None] = dict.fromkeys(played)
        for depth in range(len(path) - 1, -1, -1):
            node = path[depth]
            node.visits += 1
            if depth:
                node.wins += winner == colors[depth - 1]
            mover = colors[depth] if depth < len(colors) else color
            if depth < len(tree_moves):
                later[(colors[depth], tree_moves[depth])] = None
            for move, child in node.children.items():
                if (mover, move) in later:
                    child.amaf_visits += 1
                    child.amaf_wins += winner == mover
