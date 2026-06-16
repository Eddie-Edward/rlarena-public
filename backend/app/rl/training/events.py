"""Canonical event type names streamed from the trainer to the worker/clients.

Defined in one place so the trainer, worker, and WebSocket layer agree on the wire
format without stringly-typed duplication.
"""

from __future__ import annotations

from enum import StrEnum


class EventType(StrEnum):
    RUN_STARTED = "run_started"
    EPISODE_METRIC = "episode_metric"
    TRAINING_METRIC = "training_metric"
    GAME_FRAME = "game_frame"
    CHECKPOINT_SAVED = "checkpoint_saved"
    RUN_COMPLETED = "run_completed"
    RUN_FAILED = "run_failed"
    RUN_CANCELLED = "run_cancelled"
