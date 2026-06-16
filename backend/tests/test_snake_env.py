"""Tests for the custom Snake environment."""

from __future__ import annotations

import numpy as np
import pytest

from app.rl.envs.snake_env import ACTION_SIZE, OBSERVATION_SIZE, SnakeConfig, SnakeEnv


def test_reset_is_deterministic_with_seed():
    e1 = SnakeEnv(seed=123)
    e2 = SnakeEnv(seed=123)
    o1, _ = e1.reset(seed=123)
    o2, _ = e2.reset(seed=123)

    assert e1.food == e2.food
    assert np.array_equal(o1, o2)

    # Identical action sequences must produce identical trajectories.
    for action in (0, 1, 0, 2, 0):
        r1 = e1.step(action)
        r2 = e2.step(action)
        assert np.array_equal(r1[0], r2[0])
        assert r1[1] == r2[1]
        assert r1[2] == r2[2]


def test_step_returns_valid_observation_reward_done_info():
    env = SnakeEnv(seed=5)
    obs, info = env.reset(seed=5)
    assert obs.shape == (OBSERVATION_SIZE,)
    assert obs.dtype == np.float32

    obs, reward, done, info = env.step(0)
    assert obs.shape == (OBSERVATION_SIZE,)
    assert isinstance(reward, float)
    assert isinstance(done, bool)
    assert isinstance(info, dict)
    assert {"score", "steps", "snake_length"} <= set(info)
    # All features are normalized into [0, 1].
    assert obs.min() >= 0.0
    assert obs.max() <= 1.0


def test_collision_with_wall_ends_episode():
    env = SnakeEnv(SnakeConfig(board_size=6), seed=0)
    env.reset(seed=0)
    done = False
    reward = 0.0
    steps = 0
    while not done and steps < 20:
        _, reward, done, _ = env.step(0)  # keep heading right into the wall
        steps += 1
    assert done
    assert reward == env.config.reward_death


def test_eating_food_increases_score_and_length():
    env = SnakeEnv(SnakeConfig(board_size=10), seed=1)
    env.reset(seed=1)
    head = env.snake[0]
    # Place food directly ahead so a straight step eats it.
    env.food = (head[0] + env.direction[0], head[1] + env.direction[1])
    length_before = len(env.snake)

    _, reward, done, _ = env.step(0)

    assert not done
    assert env.score == 1
    assert len(env.snake) == length_before + 1
    assert reward == env.config.reward_food


def test_invalid_action_raises():
    env = SnakeEnv(seed=0)
    env.reset(seed=0)
    with pytest.raises(ValueError):
        env.step(5)


def test_action_and_observation_sizes():
    assert ACTION_SIZE == 3
    assert OBSERVATION_SIZE == 20
