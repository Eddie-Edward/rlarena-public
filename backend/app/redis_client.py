"""Redis connection helpers and channel naming.

Used for both the RQ job queue and the worker -> API pub/sub event stream.
"""

from __future__ import annotations

import redis

from app.config import get_settings


def get_redis(*, decode_responses: bool = True) -> redis.Redis:
    """Synchronous Redis client.

    Pub/sub publishing uses ``decode_responses=True`` (we publish JSON strings). RQ
    requires raw bytes, so the queue passes ``decode_responses=False``.
    """
    return redis.from_url(get_settings().redis_url, decode_responses=decode_responses)


def run_channel(run_id: object) -> str:
    """Pub/sub channel name carrying a single run's event stream."""
    return f"rlarena:run:{run_id}:events"
