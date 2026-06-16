"""Pydantic request/response schemas for the REST API.

REST payloads use snake_case (matching the DB columns). The WebSocket event stream
uses camelCase (matching the trainer's emitted events) — see ``app/ws``.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models import RunStatus

# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------


class RunConfig(BaseModel):
    """User-tunable hyperparameters. ``extra='forbid'`` rejects unknown keys."""

    model_config = ConfigDict(extra="forbid")

    board_size: int = Field(12, ge=5, le=30)
    max_episodes: int = Field(300, ge=1, le=5000)
    learning_rate: float = Field(1e-3, gt=0, le=1.0)
    epsilon_decay_steps: int = Field(20_000, ge=100, le=1_000_000)
    gamma: float = Field(0.99, gt=0, le=1.0)
    batch_size: int = Field(64, ge=1, le=1024)
    reward_shaping: bool = True
    double_dqn: bool = False


class RunCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    seed: int = Field(0, ge=0, le=2**31 - 1)
    config: RunConfig = Field(default_factory=RunConfig)


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------


class RunCreated(BaseModel):
    id: UUID
    status: RunStatus


class RunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    game: str
    algorithm: str
    status: RunStatus
    seed: int
    best_eval_score: float | None = None
    best_train_score: float | None = None
    total_episodes: int
    total_steps: int
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_seconds: float | None = None


class ReplayMeta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    episode: int
    score: float
    frame_count: int
    created_at: datetime


class RunDetail(RunSummary):
    config: dict[str, Any]
    error_message: str | None = None
    best_replay: ReplayMeta | None = None


class MetricPoint(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    episode: int
    step: int
    reward: float
    mean_reward_20: float | None = None
    loss: float | None = None
    epsilon: float | None = None
    episode_length: int
    eval_score: float | None = None


class ReplayResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    run_id: UUID
    episode: int
    score: float
    frames_json: list[dict[str, Any]]
    created_at: datetime


class RunComparisonEntry(BaseModel):
    run: RunSummary
    metrics: list[MetricPoint]


class RunComparison(BaseModel):
    runs: list[RunComparisonEntry]


class LeaderboardRow(BaseModel):
    rank: int
    run_id: UUID
    name: str
    score: float
    algorithm: str
    game: str
    seed: int
    total_episodes: int
    created_at: datetime


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "rlarena-backend"
    version: str
