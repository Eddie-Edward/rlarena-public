"""Persistence for training metrics, checkpoints, and best-episode replays."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import Checkpoint, Metric, Replay, Run


def record_episode_metric(db: Session, run_id: uuid.UUID, data: dict[str, Any]) -> Metric:
    """Persist one episode's metrics and update the run's live aggregates.

    ``data`` uses the camelCase keys emitted by the trainer.
    """
    metric = Metric(
        run_id=run_id,
        episode=int(data["episode"]),
        step=int(data.get("step", 0)),
        reward=float(data["reward"]),
        mean_reward_20=_opt_float(data.get("meanReward20")),
        loss=_opt_float(data.get("loss")),
        epsilon=_opt_float(data.get("epsilon")),
        episode_length=int(data.get("episodeLength", 0)),
        eval_score=_opt_float(data.get("evalScore")),
    )
    db.add(metric)

    # Keep the run row live so the dashboard reflects progress before completion.
    run = db.get(Run, run_id)
    if run is not None:
        run.total_episodes = int(data["episode"])
        run.total_steps = int(data.get("step", run.total_steps))
        score = _opt_float(data.get("score"))
        if score is not None and (run.best_train_score is None or score > run.best_train_score):
            run.best_train_score = score
        eval_score = _opt_float(data.get("evalScore"))
        if eval_score is not None and (
            run.best_eval_score is None or eval_score > run.best_eval_score
        ):
            run.best_eval_score = eval_score

    db.commit()
    db.refresh(metric)
    return metric


def record_checkpoint(
    db: Session,
    run_id: uuid.UUID,
    *,
    episode: int,
    eval_score: float | None,
    path: str,
) -> Checkpoint:
    checkpoint = Checkpoint(run_id=run_id, episode=episode, eval_score=eval_score, path=path)
    db.add(checkpoint)
    db.commit()
    db.refresh(checkpoint)
    return checkpoint


def save_best_replay(
    db: Session,
    run_id: uuid.UUID,
    *,
    frames: list[dict[str, Any]],
    episode: int,
    score: float,
) -> Replay:
    """Store the best replay for a run, replacing any previous one (frames are large)."""
    db.execute(delete(Replay).where(Replay.run_id == run_id))
    replay = Replay(run_id=run_id, episode=episode, score=score, frames_json=frames)
    db.add(replay)
    db.commit()
    db.refresh(replay)
    return replay


def _opt_float(value: Any) -> float | None:
    return None if value is None else float(value)
