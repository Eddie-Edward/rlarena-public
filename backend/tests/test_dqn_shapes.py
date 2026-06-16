"""Tests for the DQN network and agent tensor shapes / mechanics."""

from __future__ import annotations

import numpy as np
import torch

from app.rl.agents.dqn import DQNAgent, DQNConfig
from app.rl.agents.networks import QNetwork
from app.rl.envs.snake_env import ACTION_SIZE, OBSERVATION_SIZE


def test_qnetwork_output_shape():
    net = QNetwork(OBSERVATION_SIZE, ACTION_SIZE)
    out = net(torch.zeros(32, OBSERVATION_SIZE))
    assert out.shape == (32, ACTION_SIZE)


def test_agent_act_returns_valid_action():
    cfg = DQNConfig(obs_dim=OBSERVATION_SIZE, action_dim=ACTION_SIZE, seed=0)
    agent = DQNAgent(cfg)
    state = np.zeros(OBSERVATION_SIZE, dtype=np.float32)
    for _ in range(20):
        action = agent.act(state)
        assert action in (0, 1, 2)


def test_agent_learn_returns_loss_after_warmup():
    cfg = DQNConfig(
        obs_dim=OBSERVATION_SIZE,
        action_dim=ACTION_SIZE,
        learning_starts=10,
        batch_size=8,
        target_update_every=5,
        seed=0,
    )
    agent = DQNAgent(cfg)
    state = np.zeros(OBSERVATION_SIZE, dtype=np.float32)

    # Not enough samples yet -> no gradient step.
    assert agent.learn() is None

    for i in range(30):
        nxt = np.random.default_rng(i).random(OBSERVATION_SIZE).astype(np.float32)
        agent.observe(state, i % 3, 1.0, nxt, False)
        state = nxt

    loss = agent.learn()
    assert loss is not None
    assert loss >= 0.0
    assert agent.learn_steps == 1


def test_double_dqn_learns_a_step():
    cfg = DQNConfig(
        obs_dim=OBSERVATION_SIZE,
        action_dim=ACTION_SIZE,
        learning_starts=10,
        batch_size=8,
        target_update_every=5,
        double_dqn=True,
        seed=0,
    )
    agent = DQNAgent(cfg)
    assert agent.config.double_dqn is True
    state = np.zeros(OBSERVATION_SIZE, dtype=np.float32)
    for i in range(30):
        nxt = np.random.default_rng(i).random(OBSERVATION_SIZE).astype(np.float32)
        agent.observe(state, i % 3, 1.0, nxt, False)
        state = nxt
    loss = agent.learn()
    assert loss is not None
    assert loss >= 0.0


def test_greedy_action_is_deterministic():
    cfg = DQNConfig(obs_dim=OBSERVATION_SIZE, action_dim=ACTION_SIZE, seed=0)
    agent = DQNAgent(cfg)
    state = np.random.default_rng(0).random(OBSERVATION_SIZE).astype(np.float32)
    assert agent.act(state, greedy=True) == agent.act(state, greedy=True)


def test_epsilon_decays_monotonically():
    cfg = DQNConfig(
        obs_dim=OBSERVATION_SIZE,
        action_dim=ACTION_SIZE,
        epsilon_start=1.0,
        epsilon_end=0.05,
        epsilon_decay_steps=100,
        seed=0,
    )
    agent = DQNAgent(cfg)
    start = agent.epsilon
    for _ in range(50):
        agent.act(np.zeros(OBSERVATION_SIZE, dtype=np.float32))
    mid = agent.epsilon
    assert start > mid >= cfg.epsilon_end
