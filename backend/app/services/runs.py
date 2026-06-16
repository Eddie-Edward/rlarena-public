"""Run lifecycle persistence: create, query, and status transitions."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import Metric, Replay, Run, RunStatus
from app.schemas import RunCreate

_ACTIVE_STATUSES = (RunStatus.queued, RunStatus.running)


def create_run(db: Session, payload: RunCreate) -> Run:
    run = Run(
        name=payload.name,
        seed=payload.seed,
        algorithm="double_dqn" if payload.config.double_dqn else "dqn",
        config_json=payload.config.model_dump(),
        status=RunStatus.queued,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def list_runs(db: Session, limit: int = 50) -> list[Run]:
    stmt = select(Run).order_by(desc(Run.created_at)).limit(limit)
    return list(db.scalars(stmt))


def get_run(db: Session, run_id: uuid.UUID) -> Run | None:
    return db.get(Run, run_id)


def request_cancel(db: Session, run: Run) -> Run:
    """Mark an active run as cancelling; the worker stops at its next checkpoint."""
    if run.status in _ACTIVE_STATUSES:
        run.status = RunStatus.cancelling
        db.commit()
        db.refresh(run)
    return run


def is_cancelling(db: Session, run_id: uuid.UUID) -> bool:
    """Lightweight cancellation poll used by the worker (expires the cached row)."""
    status = db.scalar(select(Run.status).where(Run.id == run_id))
    return status == RunStatus.cancelling


def get_metrics(db: Session, run_id: uuid.UUID) -> list[Metric]:
    stmt = select(Metric).where(Metric.run_id == run_id).order_by(Metric.episode, Metric.id)
    return list(db.scalars(stmt))


def get_best_replay(db: Session, run_id: uuid.UUID) -> Replay | None:
    stmt = (
        select(Replay)
        .where(Replay.run_id == run_id)
        .order_by(desc(Replay.score), desc(Replay.episode))
        .limit(1)
    )
    return db.scalars(stmt).first()


def duration_seconds(run: Run) -> float | None:
    if run.started_at is None:
        return None
    end = run.completed_at or datetime.now(UTC)
    # started_at may be naive when read back from SQLite; assume UTC.
    start = run.started_at
    if start.tzinfo is None:
        start = start.replace(tzinfo=UTC)
    if end.tzinfo is None:
        end = end.replace(tzinfo=UTC)
    return max(0.0, (end - start).total_seconds())


# -- worker-side status transitions ----------------------------------------


def mark_running(db: Session, run_id: uuid.UUID) -> None:
    run = db.get(Run, run_id)
    if run is None:
        return
    run.status = RunStatus.running
    run.started_at = datetime.now(UTC)
    db.commit()


def mark_completed(
    db: Session,
    run_id: uuid.UUID,
    *,
    best_eval_score: float | None,
    best_train_score: float | None,
    total_episodes: int,
    total_steps: int,
) -> None:
    run = db.get(Run, run_id)
    if run is None:
        return
    run.status = RunStatus.completed
    run.completed_at = datetime.now(UTC)
    run.best_eval_score = best_eval_score
    run.best_train_score = best_train_score
    run.total_episodes = total_episodes
    run.total_steps = total_steps
    db.commit()


def mark_failed(db: Session, run_id: uuid.UUID, error: str) -> None:
    run = db.get(Run, run_id)
    if run is None:
        return
    run.status = RunStatus.failed
    run.completed_at = datetime.now(UTC)
    run.error_message = error[:2000]
    db.commit()


def mark_cancelled(
    db: Session, run_id: uuid.UUID, *, total_episodes: int, total_steps: int
) -> None:
    run = db.get(Run, run_id)
    if run is None:
        return
    run.status = RunStatus.cancelled
    run.completed_at = datetime.now(UTC)
    run.total_episodes = total_episodes
    run.total_steps = total_steps
    db.commit()
