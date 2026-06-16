"""Checkpoint serialization helpers (thin wrapper over ``torch.save``/``load``)."""

from __future__ import annotations

import os
from typing import Any

import torch


def save_checkpoint(agent_state: dict[str, Any], path: str, meta: dict[str, Any]) -> str:
    """Persist an agent state dict plus metadata to ``path``. Returns the path."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    torch.save({"agent": agent_state, "meta": meta}, path)
    return path


def load_checkpoint(path: str) -> dict[str, Any]:
    """Load a checkpoint onto CPU."""
    return torch.load(path, map_location="cpu")
