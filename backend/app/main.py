"""FastAPI application factory and ASGI entrypoint."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import health, leaderboard, runs
from app.config import get_settings
from app.ws import routes as ws_routes


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="RLArena API",
        version=__version__,
        description=(
            "Launch, watch, replay, and rank reinforcement-learning agents "
            "as they learn to play Snake."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.backend_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(runs.router)
    app.include_router(leaderboard.router)
    app.include_router(ws_routes.router)

    return app


app = create_app()
