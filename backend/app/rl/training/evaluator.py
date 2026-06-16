"""Greedy evaluation of a trained agent, with optional frame recording for replays."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.rl.agents.dqn import DQNAgent
from app.rl.envs.snake_env import SnakeConfig, SnakeEnv


@dataclass
class EvalResult:
    mean_score: float
    best_score: float
    mean_reward: float
    best_frames: list[dict[str, Any]] = field(default_factory=list)


def evaluate(
    agent: DQNAgent,
    env_config: SnakeConfig,
    episodes: int,
    seed: int,
    *,
    label_episode: int = 0,
) -> EvalResult:
    """Run ``episodes`` greedy episodes and return aggregate scores + best replay.

    Each eval episode is seeded deterministically (offset from ``seed``) so eval is
    reproducible and independent of training-time randomness.
    """
    scores: list[int] = []
    rewards: list[float] = []
    best_score = -1
    best_frames: list[dict[str, Any]] = []

    for i in range(episodes):
        env = SnakeEnv(env_config, seed=seed + 10_000 + i)
        state, _ = env.reset(seed=seed + 10_000 + i)
        frames = [env.frame(label_episode)]
        total_reward = 0.0
        done = False
        while not done:
            action = agent.act(state, greedy=True)
            state, reward, done, _ = env.step(action)
            total_reward += reward
            frames.append(env.frame(label_episode))

        scores.append(env.score)
        rewards.append(total_reward)
        if env.score > best_score:
            best_score = env.score
            best_frames = frames

    n = max(1, len(scores))
    return EvalResult(
        mean_score=sum(scores) / n,
        best_score=float(best_score),
        mean_reward=sum(rewards) / n,
        best_frames=best_frames,
    )
