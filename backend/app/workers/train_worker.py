"""The RQ job that runs a training run end-to-end.

Wires the (infra-agnostic) :class:`~app.rl.training.trainer.Trainer` to the database,
Redis pub/sub, and on-disk checkpoints via callbacks.
"""

from __future__ import annotations

import contextlib
import json
import os
import uuid
from typing import Any

from app.config import get_settings
from app.db import SessionLocal
from app.redis_client import get_redis, run_channel
from app.rl.training.events import EventType
from app.rl.training.serialization import save_checkpoint
from app.rl.training.trainer import TrainConfig, Trainer
from app.services import leaderboard as leaderboard_service
from app.services import metrics as metrics_service
from app.services import runs as runs_service


def run_training_job(run_id_str: str) -> None:
    run_id = uuid.UUID(run_id_str)
    settings = get_settings()
    db = SessionLocal()
    redis = get_redis()  # decode_responses=True; we publish JSON strings
    channel = run_channel(run_id)

    def publish(event_type: str, data: dict[str, Any]) -> None:
        redis.publish(channel, json.dumps({"type": str(event_type), "data": data}))

    try:
        run = runs_service.get_run(db, run_id)
        if run is None:
            return

        runs_service.mark_running(db, run_id)
        config = TrainConfig.from_dict({**run.config_json, "seed": run.seed})

        def emit(event_type: str, data: dict[str, Any]) -> None:
            # Always stream to the browser; persist only the durable events.
            publish(event_type, data)
            if event_type == EventType.EPISODE_METRIC:
                metrics_service.record_episode_metric(db, run_id, data)
            elif event_type == EventType.CHECKPOINT_SAVED and data.get("path"):
                metrics_service.record_checkpoint(
                    db,
                    run_id,
                    episode=int(data["episode"]),
                    eval_score=data.get("evalScore"),
                    path=str(data["path"]),
                )

        def should_cancel() -> bool:
            db.expire_all()  # ensure a fresh read of the run status
            return runs_service.is_cancelling(db, run_id)

        def on_checkpoint(agent_state: dict[str, Any], episode: int, eval_score: float) -> str:
            path = os.path.join(
                settings.artifact_dir, "checkpoints", str(run_id), f"ep{episode:05d}.pt"
            )
            return save_checkpoint(
                agent_state,
                path,
                {"run_id": str(run_id), "episode": episode, "eval_score": eval_score},
            )

        def on_best_replay(frames: list[dict[str, Any]], episode: int, score: float) -> None:
            metrics_service.save_best_replay(
                db, run_id, frames=frames, episode=episode, score=score
            )

        trainer = Trainer(
            config,
            emit=emit,
            should_cancel=should_cancel,
            on_checkpoint=on_checkpoint,
            on_best_replay=on_best_replay,
        )
        result = trainer.run()

        if result.status == "completed":
            runs_service.mark_completed(
                db,
                run_id,
                best_eval_score=result.best_eval_score,
                best_train_score=result.best_train_score,
                total_episodes=result.total_episodes,
                total_steps=result.total_steps,
            )
            completed = runs_service.get_run(db, run_id)
            if completed is not None:
                leaderboard_service.record_entry(db, completed)
        elif result.status == "cancelled":
            runs_service.mark_cancelled(
                db,
                run_id,
                total_episodes=result.total_episodes,
                total_steps=result.total_steps,
            )
        else:  # failed — the trainer already emitted run_failed
            runs_service.mark_failed(db, run_id, result.error or "unknown training error")

    except Exception as exc:  # safety net for infra errors outside the trainer
        db.rollback()  # clear any failed transaction before the safety-net write
        runs_service.mark_failed(db, run_id, str(exc))
        with contextlib.suppress(Exception):
            publish(EventType.RUN_FAILED, {"error": str(exc)})
        raise
    finally:
        db.close()
