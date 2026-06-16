"""Tests for the experience replay buffer."""

from __future__ import annotations

import numpy as np
import pytest

from app.rl.agents.replay_buffer import ReplayBuffer


def _push_n(buffer: ReplayBuffer, n: int, obs_dim: int) -> None:
    for i in range(n):
        state = np.full(obs_dim, i, dtype=np.float32)
        buffer.push(state, i % 3, float(i), state + 1, bool(i % 2))


def test_push_and_len_respects_capacity():
    buffer = ReplayBuffer(capacity=5, obs_dim=4, seed=0)
    _push_n(buffer, 3, 4)
    assert len(buffer) == 3
    assert not buffer.is_full

    _push_n(buffer, 5, 4)  # total 8 pushes into capacity 5
    assert len(buffer) == 5
    assert buffer.is_full


def test_sample_shapes_and_dtypes():
    buffer = ReplayBuffer(capacity=100, obs_dim=6, seed=1)
    _push_n(buffer, 50, 6)
    batch = buffer.sample(16)

    assert batch.states.shape == (16, 6)
    assert batch.next_states.shape == (16, 6)
    assert batch.actions.shape == (16,)
    assert batch.rewards.shape == (16,)
    assert batch.dones.shape == (16,)
    assert batch.actions.dtype == np.int64
    assert batch.states.dtype == np.float32


def test_sample_more_than_available_raises():
    buffer = ReplayBuffer(capacity=10, obs_dim=3, seed=2)
    _push_n(buffer, 4, 3)
    with pytest.raises(ValueError):
        buffer.sample(8)


def test_ring_buffer_overwrites_oldest():
    buffer = ReplayBuffer(capacity=3, obs_dim=2, seed=0)
    _push_n(buffer, 5, 2)  # values 0..4; only 2,3,4 should remain
    stored = {int(row[0]) for row in buffer._states}
    assert stored == {2, 3, 4}


def test_invalid_capacity_raises():
    with pytest.raises(ValueError):
        ReplayBuffer(capacity=0, obs_dim=4)
