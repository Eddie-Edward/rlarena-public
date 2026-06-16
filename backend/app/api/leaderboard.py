"""Leaderboard endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import LeaderboardRow
from app.services import leaderboard as leaderboard_service

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


@router.get("", response_model=list[LeaderboardRow])
def get_leaderboard(
    game: str = "snake",
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[LeaderboardRow]:
    return leaderboard_service.get_leaderboard(db, game=game, limit=limit)
