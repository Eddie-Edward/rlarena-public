"""The DQN training loop for Snake.

The trainer is deliberately decoupled from infrastructure: it emits events through a
callback and polls a cancellation callback, so the same loop powers both the
local smoke test (no DB/Redis) and the production worker (DB + Redis pub/sub).
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.rl.agents.dqn import DQNAgent, DQNConfig
from app.rl.envs.snake_env import ACTION_SIZE, OBSERVATION_SIZE, SnakeConfig, SnakeEnv
from app.rl.training.evaluator import evaluate
from app.rl.training.events import EventType
from app.rl.utils.seeding import set_global_seed

# Callback signatures.
EmitFn = Callable[[str, dict[str, Any]], None]
CancelFn = Callable[[], bool]
CheckpointFn = Callable[[dict[str, Any], int, float], str | None]
BestReplayFn = Callable[[list[dict[str, Any]], int, float], None]


@dataclass
class TrainConfig:
    """Full training configuration (env + agent + schedule)."""

    # Environment.
    board_size: int = 12
    max_steps_without_food: int | None = None
    reward_shaping: bool = True
    reward_food: float = 10.0
    reward_death: float = -10.0
    reward_step: float = -0.01
    reward_closer: float = 0.1
    reward_farther: float = -0.1
    # Agent.
    learning_rate: float = 1e-3
    gamma: float = 0.99
    batch_size: int = 64
    buffer_capacity: int = 50_000
    target_update_every: int = 500
    epsilon_start: float = 1.0
    epsilon_end: float = 0.05
    epsilon_decay_steps: int = 20_000
    learning_starts: int = 1_000
    max_grad_norm: float = 10.0
    double_dqn: bool = False
    # Schedule.
    max_episodes: int = 500
    eval_every: int = 25
    eval_episodes: int = 5
    frame_every: int = 5  # emit a game_frame every N env steps (throttling)
    training_metric_every: int = 50  # emit a training_metric every N gradient steps
    cancel_check_every: int = 128  # poll cancellation every N steps within an episode
    seed: int = 0
    device: str = "cpu"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TrainConfig:
        """Build a TrainConfig from a (possibly partial) dict, ignoring unknown keys."""
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class TrainResult:
    status: str  # "completed" | "cancelled" | "failed"
    best_eval_score: float | None
    best_train_score: float | None
    total_episodes: int
    total_steps: int
    error: str | None = None


class Trainer:
    def __init__(
        self,
        config: TrainConfig,
        *,
        emit: EmitFn | None = None,
        should_cancel: CancelFn | None = None,
        on_checkpoint: CheckpointFn | None = None,
        on_best_replay: BestReplayFn | None = None,
    ) -> None:
        self.config = config
        self._emit: EmitFn = emit or (lambda _t, _d: None)
        self._should_cancel: CancelFn = should_cancel or (lambda: False)
        self._on_checkpoint = on_checkpoint
        self._on_best_replay = on_best_replay
        # Populated during run() so callers (e.g. the smoke test) can evaluate the
        # trained agent afterwards.
        self.agent: DQNAgent | None = None

    def _env_config(self) -> SnakeConfig:
        c = self.config
        return SnakeConfig(
            board_size=c.board_size,
            max_steps_without_food=c.max_steps_without_food,
            reward_food=c.reward_food,
            reward_death=c.reward_death,
            reward_step=c.reward_step,
            reward_shaping=c.reward_shaping,
            reward_closer=c.reward_closer,
            reward_farther=c.reward_farther,
        )

    def _agent_config(self) -> DQNConfig:
        c = self.config
        return DQNConfig(
            obs_dim=OBSERVATION_SIZE,
            action_dim=ACTION_SIZE,
            buffer_capacity=c.buffer_capacity,
            batch_size=c.batch_size,
            gamma=c.gamma,
            learning_rate=c.learning_rate,
            target_update_every=c.target_update_every,
            epsilon_start=c.epsilon_start,
            epsilon_end=c.epsilon_end,
            epsilon_decay_steps=c.epsilon_decay_steps,
            learning_starts=c.learning_starts,
            max_grad_norm=c.max_grad_norm,
            double_dqn=c.double_dqn,
            device=c.device,
            seed=c.seed,
        )

    def run(self) -> TrainResult:
        c = self.config
        set_global_seed(c.seed)
        env_config = self._env_config()

        self._emit(EventType.RUN_STARTED, {"maxEpisodes": c.max_episodes, "seed": c.seed})

        agent: DQNAgent | None = None
        episode = 0
        status = "completed"
        best_eval: float | None = None
        best_train: float | None = None
        best_replay_score = -1.0
        reward_window: deque[float] = deque(maxlen=20)

        try:
            env = SnakeEnv(env_config, seed=c.seed)
            agent = DQNAgent(self._agent_config())
            self.agent = agent

            for episode in range(1, c.max_episodes + 1):
                if self._should_cancel():
                    status = "cancelled"
                    break

                state, _ = env.reset(seed=c.seed + episode)
                ep_reward = 0.0
                ep_len = 0
                last_loss: float | None = None
                done = False

                while not done:
                    action = agent.act(state)
                    next_state, reward, done, _ = env.step(action)
                    agent.observe(state, action, reward, next_state, done)

                    loss = agent.learn()
                    if loss is not None:
                        last_loss = loss
                        if agent.learn_steps % c.training_metric_every == 0:
                            self._emit(
                                EventType.TRAINING_METRIC,
                                {"step": agent.total_steps, "loss": loss, "epsilon": agent.epsilon},
                            )

                    state = next_state
                    ep_reward += reward
                    ep_len += 1

                    # Throttle the live board stream.
                    if agent.total_steps % c.frame_every == 0 or done:
                        self._emit(EventType.GAME_FRAME, env.frame(episode))

                    # Allow responsive cancellation inside long episodes.
                    if ep_len % c.cancel_check_every == 0 and self._should_cancel():
                        status = "cancelled"
                        done = True

                if status == "cancelled":
                    break

                reward_window.append(ep_reward)
                mean_reward_20 = sum(reward_window) / len(reward_window)
                best_train = env.score if best_train is None else max(best_train, env.score)

                eval_score: float | None = None
                if episode % c.eval_every == 0:
                    result = evaluate(
                        agent, env_config, c.eval_episodes, c.seed, label_episode=episode
                    )
                    eval_score = result.mean_score
                    best_eval = eval_score if best_eval is None else max(best_eval, eval_score)

                    path = None
                    if self._on_checkpoint is not None:
                        path = self._on_checkpoint(agent.state_dict(), episode, eval_score)
                    self._emit(
                        EventType.CHECKPOINT_SAVED,
                        {"episode": episode, "evalScore": eval_score, "path": path},
                    )

                    if result.best_score > best_replay_score:
                        best_replay_score = result.best_score
                        if self._on_best_replay is not None:
                            self._on_best_replay(result.best_frames, episode, result.best_score)

                self._emit(
                    EventType.EPISODE_METRIC,
                    {
                        "episode": episode,
                        "step": agent.total_steps,
                        "reward": ep_reward,
                        "meanReward20": mean_reward_20,
                        "loss": last_loss,
                        "epsilon": agent.epsilon,
                        "episodeLength": ep_len,
                        "evalScore": eval_score,
                        "score": env.score,
                    },
                )

            total_steps = agent.total_steps if agent else 0

            if status == "cancelled":
                self._emit(
                    EventType.RUN_CANCELLED,
                    {"totalEpisodes": episode, "totalSteps": total_steps},
                )
            else:
                self._emit(
                    EventType.RUN_COMPLETED,
                    {
                        "bestEvalScore": best_eval,
                        "bestTrainScore": best_train,
                        "totalEpisodes": episode,
                        "totalSteps": total_steps,
                    },
                )

            return TrainResult(
                status=status,
                best_eval_score=best_eval,
                best_train_score=best_train,
                total_episodes=episode,
                total_steps=total_steps,
            )

        except Exception as exc:  # surface real errors; never fake a result
            total_steps = agent.total_steps if agent else 0
            self._emit(EventType.RUN_FAILED, {"error": str(exc)})
            return TrainResult(
                status="failed",
                best_eval_score=best_eval,
                best_train_score=best_train,
                total_episodes=episode,
                total_steps=total_steps,
                error=str(exc),
            )
