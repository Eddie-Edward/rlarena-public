"""Run management endpoints."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Run
from app.schemas import (
    MetricPoint,
    ReplayMeta,
    ReplayResponse,
    RunComparison,
    RunComparisonEntry,
    RunCreate,
    RunCreated,
    RunDetail,
    RunSummary,
)
from app.services import runs as runs_service

router = APIRouter(prefix="/api/runs", tags=["runs"])

# Number of runs that can be compared at once.
MIN_COMPARE_RUNS = 2
MAX_COMPARE_RUNS = 4


def get_enqueue() -> Callable[[UUID], object]:
    """Return the training-enqueue callable.

    Indirected through a dependency so tests can override it without Redis/RQ.
    """
    from app.workers.queue import enqueue_training

    return enqueue_training


def _to_summary(run: Run) -> RunSummary:
    summary = RunSummary.model_validate(run)
    summary.duration_seconds = runs_service.duration_seconds(run)
    return summary


def _to_detail(db: Session, run: Run) -> RunDetail:
    base = _to_summary(run).model_dump()
    best = runs_service.get_best_replay(db, run.id)
    best_meta = (
        ReplayMeta(
            id=best.id,
            episode=best.episode,
            score=best.score,
            frame_count=len(best.frames_json),
            created_at=best.created_at,
        )
        if best is not None
        else None
    )
    return RunDetail(
        **base,
        config=run.config_json,
        error_message=run.error_message,
        best_replay=best_meta,
    )


def _get_run_or_404(db: Session, run_id: UUID) -> Run:
    run = runs_service.get_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    return run


@router.post("", response_model=RunCreated, status_code=status.HTTP_201_CREATED)
def create_run(
    payload: RunCreate,
    db: Session = Depends(get_db),
    enqueue: Callable[[UUID], object] = Depends(get_enqueue),
) -> RunCreated:
    run = runs_service.create_run(db, payload)
    enqueue(run.id)
    return RunCreated(id=run.id, status=run.status)


@router.get("", response_model=list[RunSummary])
def list_runs(db: Session = Depends(get_db)) -> list[RunSummary]:
    return [_to_summary(run) for run in runs_service.list_runs(db)]


def _parse_compare_ids(raw: str) -> list[UUID]:
    """Parse a comma-separated id list into unique UUIDs (order preserved)."""
    parsed: list[UUID] = []
    for token in (part.strip() for part in raw.split(",")):
        if not token:
            continue
        try:
            uid = UUID(token)
        except ValueError as exc:
            # 422 literal: the named Starlette constant is deprecated across versions.
            raise HTTPException(
                status_code=422,
                detail=f"Invalid run id: {token}",
            ) from exc
        if uid not in parsed:
            parsed.append(uid)
    return parsed


# NOTE: declared before "/{run_id}" so the literal path wins over the UUID param.
@router.get("/compare", response_model=RunComparison)
def compare_runs(
    ids: str = Query(..., description="Comma-separated run ids (2-4 runs)"),
    db: Session = Depends(get_db),
) -> RunComparison:
    run_ids = _parse_compare_ids(ids)
    if not (MIN_COMPARE_RUNS <= len(run_ids) <= MAX_COMPARE_RUNS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Select between {MIN_COMPARE_RUNS} and {MAX_COMPARE_RUNS} runs to compare.",
        )
    entries: list[RunComparisonEntry] = []
    for run_id in run_ids:
        run = _get_run_or_404(db, run_id)
        metrics = [MetricPoint.model_validate(m) for m in runs_service.get_metrics(db, run_id)]
        entries.append(RunComparisonEntry(run=_to_summary(run), metrics=metrics))
    return RunComparison(runs=entries)


@router.get("/{run_id}", response_model=RunDetail)
def get_run(run_id: UUID, db: Session = Depends(get_db)) -> RunDetail:
    run = _get_run_or_404(db, run_id)
    return _to_detail(db, run)


@router.post("/{run_id}/cancel", response_model=RunSummary)
def cancel_run(run_id: UUID, db: Session = Depends(get_db)) -> RunSummary:
    run = _get_run_or_404(db, run_id)
    runs_service.request_cancel(db, run)
    return _to_summary(run)


@router.get("/{run_id}/metrics", response_model=list[MetricPoint])
def get_run_metrics(run_id: UUID, db: Session = Depends(get_db)) -> list[MetricPoint]:
    _get_run_or_404(db, run_id)
    return [MetricPoint.model_validate(m) for m in runs_service.get_metrics(db, run_id)]


@router.get("/{run_id}/replay", response_model=ReplayResponse)
def get_run_replay(run_id: UUID, db: Session = Depends(get_db)) -> ReplayResponse:
    _get_run_or_404(db, run_id)
    replay = runs_service.get_best_replay(db, run_id)
    if replay is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No replay available yet")
    return ReplayResponse.model_validate(replay)
