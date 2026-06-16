"""Optional local MCP server for RLArena.

Exposes a few NON-SENSITIVE developer helpers. It stores no credentials and talks
only to the local machine (subprocess) and the local API (http://localhost:8000).
It is NOT required to run RLArena.

Run with:  python tools/rlarena-mcp/server.py   (requires `pip install mcp`)
"""

from __future__ import annotations

import json
import subprocess
import urllib.request
from pathlib import Path

from mcp.server.fastmcp import FastMCP

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND = REPO_ROOT / "backend"
FRONTEND = REPO_ROOT / "frontend"
API_BASE = "http://localhost:8000"

mcp = FastMCP("rlarena")


def _run(cmd: list[str], cwd: Path, timeout: int = 1800) -> str:
    """Run a fixed command (no shell) and return combined output."""
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        return f"Command not found: {exc}"
    except subprocess.TimeoutExpired:
        return f"Command timed out: {' '.join(cmd)}"
    tail = (proc.stdout + proc.stderr).strip().splitlines()[-40:]
    return f"exit={proc.returncode}\n" + "\n".join(tail)


def _get_json(path: str):
    with urllib.request.urlopen(f"{API_BASE}{path}", timeout=5) as resp:  # noqa: S310 (local only)
        return json.loads(resp.read().decode())


@mcp.tool()
def list_project_commands() -> str:
    """List the common RLArena developer commands (from the Makefile)."""
    return (
        "make setup            # copy .env.example files\n"
        "make dev              # build + start the full stack\n"
        "make down             # stop the stack\n"
        "make test             # backend pytest\n"
        "make lint             # ruff + eslint\n"
        "make migrate          # alembic upgrade head\n"
        "make train-smoke      # short local DQN smoke test\n"
        "make clean-artifacts  # remove local training artifacts"
    )


@mcp.tool()
def run_backend_tests() -> str:
    """Run the backend pytest suite locally and return the summary."""
    return _run(["pytest", "-q"], cwd=BACKEND)


@mcp.tool()
def run_frontend_build() -> str:
    """Run the frontend production build (npm run build)."""
    return _run(["npm", "run", "build"], cwd=FRONTEND)


@mcp.tool()
def summarize_latest_metrics(limit: int = 5) -> str:
    """Summarize the most recent runs and leaderboard from the local API.

    Requires the API to be running locally (docker compose up).
    """
    try:
        runs = _get_json("/api/runs")[:limit]
        board = _get_json("/api/leaderboard?limit=5")
    except Exception as exc:  # noqa: BLE001
        return f"Could not reach the local API at {API_BASE}: {exc}"

    lines = ["Recent runs:"]
    for r in runs:
        lines.append(
            f"  • {r['name']} [{r['status']}] "
            f"best_eval={r['best_eval_score']} episodes={r['total_episodes']}"
        )
    lines.append("\nLeaderboard:")
    for row in board:
        lines.append(f"  #{row['rank']} {row['name']} — {row['score']}")
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
