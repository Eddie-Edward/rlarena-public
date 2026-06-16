"""Bridges Redis pub/sub to a WebSocket client.

Each connected client gets its own Redis subscription to the run's channel. Two
tasks run concurrently: one forwards Redis messages to the socket, the other watches
for client disconnects so we can tear the subscription down promptly.
"""

from __future__ import annotations

import asyncio
import contextlib

from fastapi import WebSocket, WebSocketDisconnect
from redis import asyncio as aioredis

from app.config import get_settings
from app.redis_client import run_channel


class RunEventStreamer:
    def __init__(self) -> None:
        self._settings = get_settings()

    async def stream(self, websocket: WebSocket, run_id: str) -> None:
        await websocket.accept()
        channel = run_channel(run_id)
        redis = aioredis.from_url(self._settings.redis_url, decode_responses=True)
        pubsub = redis.pubsub()
        await pubsub.subscribe(channel)

        async def forward() -> None:
            async for message in pubsub.listen():
                if message.get("type") == "message":
                    await websocket.send_text(message["data"])

        async def watch_client() -> None:
            # Drain (and ignore) client messages; raises on disconnect.
            try:
                while True:
                    await websocket.receive_text()
            except WebSocketDisconnect:
                return

        forward_task = asyncio.create_task(forward())
        watch_task = asyncio.create_task(watch_client())
        try:
            await asyncio.wait({forward_task, watch_task}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in (forward_task, watch_task):
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await task
            with contextlib.suppress(Exception):
                await pubsub.unsubscribe(channel)
                await pubsub.aclose()
                await redis.aclose()
