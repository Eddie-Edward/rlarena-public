"""RQ job queue helpers and the worker entrypoint.

Run the worker with:  ``python -m app.workers.queue``
"""

from __future__ import annotations

import uuid

from rq import Queue

from app.redis_client import get_redis

QUEUE_NAME = "rlarena-training"
# Generous timeout: long runs can take a while on CPU.
JOB_TIMEOUT = 60 * 60  # seconds


def get_queue() -> Queue:
    # RQ stores job payloads as bytes, so it must not decode responses.
    return Queue(QUEUE_NAME, connection=get_redis(decode_responses=False))


def enqueue_training(run_id: uuid.UUID) -> str:
    """Enqueue a training job for ``run_id`` and return the RQ job id."""
    job = get_queue().enqueue(
        "app.workers.train_worker.run_training_job",
        str(run_id),
        job_timeout=JOB_TIMEOUT,
    )
    return job.id


def main() -> None:
    """Start an RQ worker that consumes the training queue."""
    from rq import Worker

    connection = get_redis(decode_responses=False)
    worker = Worker([QUEUE_NAME], connection=connection)
    worker.work(with_scheduler=False)


if __name__ == "__main__":
    main()
