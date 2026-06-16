"""Tests for the run-comparison endpoint."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.models import Metric, Run, RunStatus


def _make_run_with_metrics(db: Session, name: str, n_metrics: int = 5) -> Run:
    run = Run(
        name=name,
        status=RunStatus.completed,
        seed=1,
        config_json={"board_size": 8},
        best_eval_score=3.0,
        best_train_score=4.0,
        total_episodes=n_metrics,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    for ep in range(1, n_metrics + 1):
        db.add(
            Metric(
                run_id=run.id,
                episode=ep,
                step=ep * 10,
                reward=float(ep),
                mean_reward_20=float(ep) / 2,
                loss=0.1,
                epsilon=0.9,
                episode_length=ep + 5,
                eval_score=None,
            )
        )
    db.commit()
    return run


def test_compare_two_runs_returns_metrics(client, db_session):
    a = _make_run_with_metrics(db_session, "run-a", n_metrics=5)
    b = _make_run_with_metrics(db_session, "run-b", n_metrics=3)

    res = client.get(f"/api/runs/compare?ids={a.id},{b.id}")
    assert res.status_code == 200, res.text
    body = res.json()

    assert [entry["run"]["id"] for entry in body["runs"]] == [str(a.id), str(b.id)]
    assert len(body["runs"][0]["metrics"]) == 5
    assert len(body["runs"][1]["metrics"]) == 3
    assert body["runs"][0]["metrics"][0]["episode"] == 1


def test_compare_requires_at_least_two(client, db_session):
    a = _make_run_with_metrics(db_session, "solo")
    res = client.get(f"/api/runs/compare?ids={a.id}")
    assert res.status_code == 400


def test_compare_rejects_more_than_four(client):
    ids = ",".join(str(uuid.uuid4()) for _ in range(5))
    # Count is validated before existence, so random ids are fine here.
    assert client.get(f"/api/runs/compare?ids={ids}").status_code == 400


def test_compare_deduplicates_ids(client, db_session):
    a = _make_run_with_metrics(db_session, "dupe")
    # Same id twice collapses to one -> below the minimum of two.
    assert client.get(f"/api/runs/compare?ids={a.id},{a.id}").status_code == 400


def test_compare_missing_run_returns_404(client, db_session):
    a = _make_run_with_metrics(db_session, "present")
    res = client.get(f"/api/runs/compare?ids={a.id},{uuid.uuid4()}")
    assert res.status_code == 404


def test_compare_invalid_uuid_returns_422(client):
    assert client.get("/api/runs/compare?ids=not-a-uuid,also-bad").status_code == 422


def test_compare_route_does_not_shadow_run_detail(client):
    # A normal run-detail lookup with a real UUID still 404s (not caught by /compare).
    assert client.get(f"/api/runs/{uuid.uuid4()}").status_code == 404
