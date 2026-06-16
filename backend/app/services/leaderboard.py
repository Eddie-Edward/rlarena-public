"""Leaderboard persistence and ranking."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import LeaderboardEntry, Run
from app.schemas import LeaderboardRow


def record_entry(db: Session, run: Run) -> LeaderboardEntry | None:
    """Add a leaderboard entry for a completed run (no-op without an eval score)."""
    if run.best_eval_score is None:
        return None
    entry = LeaderboardEntry(
        run_id=run.id,
        game=run.game,
        algorithm=run.algorithm,
        score=run.best_eval_score,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_leaderboard(db: Session, game: str = "snake", limit: int = 20) -> list[LeaderboardRow]:
    """Return ranked leaderboard rows joined with their run metadata."""
    stmt = (
        select(LeaderboardEntry, Run)
        .join(Run, Run.id == LeaderboardEntry.run_id)
        .where(LeaderboardEntry.game == game)
        .order_by(desc(LeaderboardEntry.score), desc(LeaderboardEntry.created_at))
        .limit(limit)
    )
    rows: list[LeaderboardRow] = []
    for rank, (entry, run) in enumerate(db.execute(stmt).all(), start=1):
        rows.append(
            LeaderboardRow(
                rank=rank,
                run_id=run.id,
                name=run.name,
                score=entry.score,
                algorithm=entry.algorithm,
                game=entry.game,
                seed=run.seed,
                total_episodes=run.total_episodes,
                created_at=run.created_at,
            )
        )
    return rows
