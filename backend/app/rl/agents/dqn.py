"""DQN agent implemented from scratch with PyTorch.

Implements the three core DQN ingredients:
  * experience replay (decorrelates samples),
  * a periodically-synced target network (stabilizes the TD target),
  * epsilon-greedy exploration with a linear decay schedule.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from torch import nn

from app.rl.agents.networks import QNetwork
from app.rl.agents.replay_buffer import ReplayBuffer


@dataclass
class DQNConfig:
    """Hyperparameters for the DQN agent (CPU-friendly defaults)."""

    obs_dim: int
    action_dim: int
    hidden_sizes: tuple[int, ...] = (128, 128)
    buffer_capacity: int = 50_000
    batch_size: int = 64
    gamma: float = 0.99
    learning_rate: float = 1e-3
    target_update_every: int = 500
    epsilon_start: float = 1.0
    epsilon_end: float = 0.05
    epsilon_decay_steps: int = 20_000
    learning_starts: int = 1_000
    max_grad_norm: float = 10.0
    # Double DQN: select the next action with the online net but evaluate it with the
    # target net, which reduces the maximization bias of vanilla DQN.
    double_dqn: bool = False
    device: str = "cpu"
    seed: int | None = None


class DQNAgent:
    """Epsilon-greedy DQN agent."""

    def __init__(self, config: DQNConfig) -> None:
        self.config = config
        self.device = torch.device(config.device)
        if config.seed is not None:
            torch.manual_seed(config.seed)
        self._rng = np.random.default_rng(config.seed)

        self.online = QNetwork(config.obs_dim, config.action_dim, config.hidden_sizes).to(
            self.device
        )
        self.target = QNetwork(config.obs_dim, config.action_dim, config.hidden_sizes).to(
            self.device
        )
        self.target.load_state_dict(self.online.state_dict())
        self.target.eval()

        self.optimizer = torch.optim.Adam(self.online.parameters(), lr=config.learning_rate)
        self.buffer = ReplayBuffer(config.buffer_capacity, config.obs_dim, seed=config.seed)

        self.total_steps = 0  # env interactions (drives epsilon)
        self.learn_steps = 0  # gradient updates (drives target sync)

    # -- acting -------------------------------------------------------------

    @property
    def epsilon(self) -> float:
        decay = max(1, self.config.epsilon_decay_steps)
        frac = max(0.0, (decay - self.total_steps) / decay)
        span = self.config.epsilon_start - self.config.epsilon_end
        return self.config.epsilon_end + span * frac

    def act(self, state: np.ndarray, *, greedy: bool = False) -> int:
        """Select an action. Training calls use epsilon-greedy; eval uses greedy."""
        if not greedy:
            self.total_steps += 1
            if self._rng.random() < self.epsilon:
                return int(self._rng.integers(0, self.config.action_dim))
        with torch.no_grad():
            s = torch.as_tensor(state, dtype=torch.float32, device=self.device).unsqueeze(0)
            q_values = self.online(s)
            return int(torch.argmax(q_values, dim=1).item())

    def observe(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        done: bool,
    ) -> None:
        self.buffer.push(state, action, reward, next_state, done)

    # -- learning -----------------------------------------------------------

    def learn(self) -> float | None:
        """Run one gradient step if enough samples are buffered. Returns the loss."""
        if len(self.buffer) < self.config.learning_starts:
            return None

        batch = self.buffer.sample(self.config.batch_size)
        states = torch.as_tensor(batch.states, device=self.device)
        actions = torch.as_tensor(batch.actions, device=self.device).unsqueeze(1)
        rewards = torch.as_tensor(batch.rewards, device=self.device).unsqueeze(1)
        next_states = torch.as_tensor(batch.next_states, device=self.device)
        dones = torch.as_tensor(batch.dones, device=self.device).unsqueeze(1)

        # Q(s, a) for the actions actually taken.
        q_values = self.online(states).gather(1, actions)

        # TD target. DQN:        r + gamma * max_a' Q_target(s', a')
        #            Double DQN:  r + gamma * Q_target(s', argmax_a' Q_online(s', a'))
        with torch.no_grad():
            if self.config.double_dqn:
                next_actions = self.online(next_states).argmax(dim=1, keepdim=True)
                next_q = self.target(next_states).gather(1, next_actions)
            else:
                next_q = self.target(next_states).max(dim=1, keepdim=True).values
            target = rewards + self.config.gamma * (1.0 - dones) * next_q

        loss = nn.functional.smooth_l1_loss(q_values, target)

        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.online.parameters(), self.config.max_grad_norm)
        self.optimizer.step()

        self.learn_steps += 1
        if self.learn_steps % self.config.target_update_every == 0:
            self.update_target()

        return float(loss.item())

    def update_target(self) -> None:
        self.target.load_state_dict(self.online.state_dict())

    # -- serialization ------------------------------------------------------

    def state_dict(self) -> dict:
        return {
            "online": self.online.state_dict(),
            "target": self.target.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "total_steps": self.total_steps,
            "learn_steps": self.learn_steps,
        }

    def load_state_dict(self, state: dict) -> None:
        self.online.load_state_dict(state["online"])
        self.target.load_state_dict(state["target"])
        self.optimizer.load_state_dict(state["optimizer"])
        self.total_steps = state.get("total_steps", 0)
        self.learn_steps = state.get("learn_steps", 0)
