"""A compact, dependency-light Snake environment (Gymnasium-style).

The observation is a 20-dimensional feature vector rather than pixels, which keeps
DQN training fast on CPU. Coordinates are ``(x, y)`` with the origin at the top-left;
``y`` increases downward, matching the canvas rendering on the frontend.

Action space (relative to the snake's current heading):
    0 = go straight
    1 = turn right
    2 = turn left
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

# Directions as (dx, dy), listed clockwise so a "turn right" is +1 and "turn left"
# is -1 (modulo 4).
_UP = (0, -1)
_RIGHT = (1, 0)
_DOWN = (0, 1)
_LEFT = (-1, 0)
_DIRECTIONS: list[tuple[int, int]] = [_UP, _RIGHT, _DOWN, _LEFT]
_DIRECTION_NAMES: dict[tuple[int, int], str] = {
    _UP: "up",
    _RIGHT: "right",
    _DOWN: "down",
    _LEFT: "left",
}

OBSERVATION_SIZE = 20
ACTION_SIZE = 3

Point = tuple[int, int]


@dataclass
class SnakeConfig:
    """Configuration for the Snake environment.

    ``max_steps_without_food`` defaults to ``board_size ** 2 * 2`` when left as None,
    which bounds episode length and discourages the agent from stalling.
    """

    board_size: int = 12
    max_steps_without_food: int | None = None
    # Reward shaping (all configurable per run).
    reward_food: float = 10.0
    reward_death: float = -10.0
    reward_step: float = -0.01
    reward_shaping: bool = True
    reward_closer: float = 0.1
    reward_farther: float = -0.1

    @property
    def step_limit_without_food(self) -> int:
        if self.max_steps_without_food is not None:
            return self.max_steps_without_food
        return self.board_size * self.board_size * 2


class SnakeEnv:
    """Minimal Snake environment with a Gymnasium-style API.

    ``reset`` returns ``(observation, info)`` and ``step`` returns
    ``(observation, reward, done, info)``. ``done`` is True on death or when the
    snake fails to eat within ``step_limit_without_food`` steps (treated as a death).
    """

    observation_size: int = OBSERVATION_SIZE
    action_size: int = ACTION_SIZE

    def __init__(self, config: SnakeConfig | None = None, seed: int | None = None) -> None:
        self.config = config or SnakeConfig()
        if self.config.board_size < 5:
            raise ValueError("board_size must be >= 5")
        self._rng = np.random.default_rng(seed)
        # Populated by reset().
        self.snake: list[Point] = []
        self.food: Point = (0, 0)
        self.direction: tuple[int, int] = _RIGHT
        self.score: int = 0
        self.steps: int = 0
        self._steps_since_food: int = 0
        self.done: bool = False
        self.reset(seed=seed)

    # -- public API ---------------------------------------------------------

    def reset(self, seed: int | None = None) -> tuple[np.ndarray, dict[str, Any]]:
        """Reset the environment. Passing ``seed`` makes the episode deterministic."""
        if seed is not None:
            self._rng = np.random.default_rng(seed)

        center = self.config.board_size // 2
        # Head first; body trails to the left so the initial heading (right) is safe.
        self.snake = [(center, center), (center - 1, center), (center - 2, center)]
        self.direction = _RIGHT
        self.score = 0
        self.steps = 0
        self._steps_since_food = 0
        self.done = False
        self._place_food()
        return self._observation(), self._info()

    def step(self, action: int) -> tuple[np.ndarray, float, bool, dict[str, Any]]:
        """Advance one step. ``action`` is 0=straight, 1=turn right, 2=turn left."""
        if self.done:
            raise RuntimeError("step() called on a finished episode; call reset() first")
        if action not in (0, 1, 2):
            raise ValueError(f"invalid action {action!r}; expected 0, 1, or 2")

        self.direction = self._turn(self.direction, action)
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        self.steps += 1
        self._steps_since_food += 1

        # Death by wall or self-collision. The tail tip is about to move, so a cell
        # occupied only by the current tail is *not* a collision unless we're growing.
        if self._hits_wall(new_head) or self._hits_body(new_head):
            self.done = True
            return self._observation(), self.config.reward_death, True, self._info()

        prev_dist = self._food_distance(head)
        ate = new_head == self.food

        self.snake.insert(0, new_head)
        if ate:
            self.score += 1
            self._steps_since_food = 0
            reward = self.config.reward_food
            won = not self._place_food()  # board full -> win
            if won:
                self.done = True
                return self._observation(), reward, True, self._info()
        else:
            self.snake.pop()  # move: drop the tail
            reward = self.config.reward_step
            if self.config.reward_shaping:
                new_dist = self._food_distance(new_head)
                if new_dist < prev_dist:
                    reward += self.config.reward_closer
                elif new_dist > prev_dist:
                    reward += self.config.reward_farther

        # Starvation: ran too long without eating -> treat as a death.
        if self._steps_since_food >= self.config.step_limit_without_food:
            self.done = True
            reward += self.config.reward_death
            info = self._info()
            info["truncated"] = True
            return self._observation(), reward, True, info

        return self._observation(), reward, False, self._info()

    def frame(self, episode: int) -> dict[str, Any]:
        """Serialize the board for the frontend / replay storage."""
        return {
            "boardSize": self.config.board_size,
            "snake": [[int(x), int(y)] for (x, y) in self.snake],
            "food": [int(self.food[0]), int(self.food[1])],
            "direction": _DIRECTION_NAMES[self.direction],
            "score": int(self.score),
            "episode": int(episode),
            "step": int(self.steps),
            "done": bool(self.done),
        }

    # -- helpers ------------------------------------------------------------

    @staticmethod
    def _turn(direction: tuple[int, int], action: int) -> tuple[int, int]:
        idx = _DIRECTIONS.index(direction)
        if action == 1:  # turn right (clockwise)
            idx = (idx + 1) % 4
        elif action == 2:  # turn left (counter-clockwise)
            idx = (idx - 1) % 4
        return _DIRECTIONS[idx]

    def _hits_wall(self, point: Point) -> bool:
        x, y = point
        size = self.config.board_size
        return x < 0 or y < 0 or x >= size or y >= size

    def _hits_body(self, point: Point, *, include_tail: bool = False) -> bool:
        body = self.snake if include_tail else self.snake[:-1]
        return point in body

    def _food_distance(self, point: Point) -> int:
        return abs(point[0] - self.food[0]) + abs(point[1] - self.food[1])

    def _place_food(self) -> bool:
        """Place food on a random empty cell. Returns False if the board is full."""
        size = self.config.board_size
        occupied = set(self.snake)
        free = [(x, y) for x in range(size) for y in range(size) if (x, y) not in occupied]
        if not free:
            return False
        idx = int(self._rng.integers(0, len(free)))
        self.food = free[idx]
        return True

    def _info(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "steps": self.steps,
            "snake_length": len(self.snake),
        }

    def _observation(self) -> np.ndarray:
        size = self.config.board_size
        head = self.snake[0]
        norm = float(size - 1)

        straight_dir = self.direction
        right_dir = self._turn(self.direction, 1)
        left_dir = self._turn(self.direction, 2)

        def danger(d: tuple[int, int]) -> float:
            cell = (head[0] + d[0], head[1] + d[1])
            return 1.0 if (self._hits_wall(cell) or self._hits_body(cell)) else 0.0

        dn = _DIRECTION_NAMES[self.direction]
        obs = np.array(
            [
                # Danger sensors (relative to heading).
                danger(straight_dir),
                danger(right_dir),
                danger(left_dir),
                # Current heading one-hot.
                1.0 if dn == "up" else 0.0,
                1.0 if dn == "down" else 0.0,
                1.0 if dn == "left" else 0.0,
                1.0 if dn == "right" else 0.0,
                # Food direction relative to the head.
                1.0 if self.food[1] < head[1] else 0.0,  # food up
                1.0 if self.food[1] > head[1] else 0.0,  # food down
                1.0 if self.food[0] < head[0] else 0.0,  # food left
                1.0 if self.food[0] > head[0] else 0.0,  # food right
                # Normalized positions.
                head[0] / norm,
                head[1] / norm,
                self.food[0] / norm,
                self.food[1] / norm,
                len(self.snake) / float(size * size),
                # Normalized wall distances.
                head[0] / norm,
                (size - 1 - head[0]) / norm,
                head[1] / norm,
                (size - 1 - head[1]) / norm,
            ],
            dtype=np.float32,
        )
        return obs
