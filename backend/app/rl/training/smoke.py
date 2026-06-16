"""Local smoke test: a short DQN run that should beat a random policy.

Requires no database or Redis. Run with:

    python -m app.rl.training.smoke

Exits non-zero if the trained agent does not outperform a random policy, so it can
double as a CI sanity check.
"""

from __future__ import annotations

import argparse
import sys
from statistics import mean

import numpy as np

from app.rl.envs.snake_env import SnakeConfig, SnakeEnv
from app.rl.training.evaluator import evaluate
from app.rl.training.events import EventType
from app.rl.training.trainer import TrainConfig, Trainer


def random_policy_score(env_config: SnakeConfig, episodes: int, seed: int) -> float:
    """Mean food score of a uniformly-random policy (the baseline to beat)."""
    rng = np.random.default_rng(seed)
    scores: list[int] = []
    for i in range(episodes):
        env = SnakeEnv(env_config, seed=seed + i)
        env.reset(seed=seed + i)
        done = False
        while not done:
            _, _, done, _ = env.step(int(rng.integers(0, 3)))
        scores.append(env.score)
    return mean(scores)


def main() -> int:
    parser = argparse.ArgumentParser(description="RLArena DQN smoke test")
    parser.add_argument("--episodes", type=int, default=150)
    parser.add_argument("--board-size", type=int, default=8)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    config = TrainConfig(
        board_size=args.board_size,
        max_episodes=args.episodes,
        seed=args.seed,
        # Faster schedule so the smoke test finishes quickly on CPU.
        epsilon_decay_steps=4_000,
        learning_starts=500,
        eval_every=25,
        eval_episodes=5,
    )
    env_config = SnakeConfig(board_size=args.board_size)

    baseline = random_policy_score(env_config, episodes=20, seed=args.seed + 777)
    print(f"Random-policy baseline mean score: {baseline:.2f}")

    last_episode = {"n": 0}

    def emit(event_type: str, data: dict) -> None:
        if event_type == EventType.EPISODE_METRIC:
            ep = data["episode"]
            if ep % 25 == 0 or ep == 1:
                print(
                    f"  ep {ep:>4}  reward={data['reward']:+.2f}  "
                    f"score={data['score']}  meanR20={data['meanReward20']:+.2f}  "
                    f"eps={data['epsilon']:.3f}"
                )
            last_episode["n"] = ep

    trainer = Trainer(config, emit=emit)
    result = trainer.run()
    print(f"Run status: {result.status}  episodes: {result.total_episodes}")

    assert trainer.agent is not None, "trainer did not create an agent"
    final = evaluate(trainer.agent, env_config, episodes=20, seed=args.seed + 999)
    print(
        f"Trained-agent eval mean score:     {final.mean_score:.2f} (best {final.best_score:.0f})"
    )

    improved = final.mean_score > baseline
    print("RESULT:", "PASS — DQN beat random policy" if improved else "FAIL — no improvement")
    return 0 if improved else 1


if __name__ == "__main__":
    sys.exit(main())
