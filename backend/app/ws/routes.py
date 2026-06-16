"""WebSocket route for streaming a single run's live events."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket

from app.ws.manager import RunEventStreamer

router = APIRouter()
_streamer = RunEventStreamer()


@router.websocket("/ws/runs/{run_id}")
async def ws_run_events(websocket: WebSocket, run_id: str) -> None:
    """Stream `run_started`, `episode_metric`, `game_frame`, ... events to the client."""
    await _streamer.stream(websocket, run_id)
