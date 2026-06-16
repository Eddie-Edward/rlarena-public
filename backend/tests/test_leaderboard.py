"""Tests for leaderboard persistence, ranking, and the API."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import LeaderboardEntry, Run, RunStatus
from app.services import leaderboard as leaderboard_service


def _make_completed_run(db: Session, name: str, score: float, *, add_entry: bool = True) -> Run:
    run = Run(
        name=name,
        status=RunStatus.completed,
        seed=1,
        config_json={},
        best_eval_score=score,
        total_episodes=100,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    if add_entry:
        db.add(LeaderboardEntry(run_id=run.id, game="snake", algorithm="dqn", score=score))
        db.commit()
    return run


def test_leaderboard_sorts_by_score_desc(client, db_session):
    _make_completed_run(db_session, "low", 3.0)
    _make_completed_run(db_session, "high", 9.5)
    _make_completed_run(db_session, "mid", 5.0)

    rows = client.get("/api/leaderboard").json()
    assert [r["name"] for r in rows] == ["high", "mid", "low"]
    assert [r["rank"] for r in rows] == [1, 2, 3]
    assert rows[0]["score"] == 9.5


def test_leaderboard_empty(client):
    assert client.get("/api/leaderboard").json() == []


def test_record_entry_requires_eval_score(db_session):
    run_without_score = Run(name="no-score", status=RunStatus.completed, seed=0, config_json={})
    db_session.add(run_without_score)
    db_session.commit()
    db_session.refresh(run_without_score)

    assert leaderboard_service.record_entry(db_session, run_without_score) is None
    assert leaderboard_service.get_leaderboard(db_session) == []


def test_record_entry_and_service_ranking(db_session):
    run = _make_completed_run(db_session, "service-run", 7.0, add_entry=False)
    entry = leaderboard_service.record_entry(db_session, run)
    assert entry is not None

    rows = leaderboard_service.get_leaderboard(db_session)
    assert len(rows) == 1
    assert rows[0].rank == 1
    assert rows[0].score == 7.0
    assert rows[0].name == "service-run"


def test_leaderboard_respects_limit(client, db_session):
    for i in range(5):
        _make_completed_run(db_session, f"run-{i}", float(i))
    rows = client.get("/api/leaderboard?limit=2").json()
    assert len(rows) == 2
    # Highest scores first.
    assert rows[0]["score"] == 4.0
    assert rows[1]["score"] == 3.0
