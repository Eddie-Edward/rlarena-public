<div align="center">

# 🐍 RLArena

**Train, watch, replay, and rank reinforcement-learning agents in real time.**

A full-stack platform for launching a Snake **DQN** training run, streaming live training
metrics and game frames into the browser over WebSockets, replaying the best episode, and
ranking runs on a leaderboard.

[![CI](https://github.com/Eddie-Edward/rlarena/actions/workflows/ci.yml/badge.svg)](https://github.com/Eddie-Edward/rlarena/actions/workflows/ci.yml)
&nbsp;![Python 3.11](https://img.shields.io/badge/python-3.11-3776ab)
&nbsp;![React 18 + TS](https://img.shields.io/badge/react-18%20%2B%20TS-61dafb)
&nbsp;![PyTorch](https://img.shields.io/badge/PyTorch-DQN-ee4c2c)
&nbsp;![License: MIT](https://img.shields.io/badge/license-MIT-green)

[Features](#-features) · [Architecture](#-architecture) · [Quickstart](#-quickstart) ·
[API](#-api) · [Why DQN](#-why-dqn-for-snake) · [Testing](#-testing) · [Security](#-security) ·
[Roadmap](#-roadmap)

</div>

---

<div align="center">

![RLArena demo — launch a Snake DQN run, watch it train live, replay the best episode, and view the leaderboard](docs/assets/demo.gif)

<sub>Launch a run → watch live metrics and the Snake board → open the completed run → replay the best episode → check the leaderboard.</sub>

</div>

---

## ❓ Problem statement

Reinforcement learning is hard to *show*. A training script prints numbers to a terminal and
saves a checkpoint, but you cannot **see** the agent learn, you cannot compare runs, and you
cannot share a result. RLArena turns an RL training loop into an observable, reproducible,
interactive product.

## 💡 Solution overview

RLArena is a small but complete experiment platform:

- A **custom Snake environment** (Gymnasium-style, compact feature vector — no pixels) and a
  **DQN agent implemented from scratch in PyTorch**, tuned to train on a normal **CPU**.
- A **FastAPI** backend that persists runs/metrics/replays to **PostgreSQL** and enqueues
  training jobs onto a **Redis / RQ** worker.
- A background **worker** that trains episode-by-episode, writes metrics to the DB, and
  **publishes live events to Redis pub/sub**.
- A **WebSocket** layer that fans those events out to the browser.
- A polished **React + TypeScript** dashboard that streams charts and the live game board,
  replays the best episode, and shows a leaderboard.

## ✨ Features

- **Launch runs** with a choice of algorithm (**DQN** or **Double DQN**) and configurable
  hyperparameters (seed, board size, episodes, learning rate, epsilon decay, reward shaping).
- **Live metrics** — reward, mean-reward(20), loss, epsilon, episode length — streamed as they
  happen via WebSocket and rendered with Recharts.
- **Live game board** — watch the Snake agent play while it trains (throttled frame stream).
- **Cancel** a run safely mid-training.
- **Run history** with status, best score, episodes, and duration.
- **Best-episode replay** with play/pause, scrubber, and speed control.
- **Run comparison** — overlay 2–4 completed runs' training curves (reward, loss, epsilon,
  episode length, eval score) and compare their final metrics in a summary table.
- **Model cards** — each run has an honest, reproducible spec: algorithm, observation /
  action spaces, hyperparameters, results, and limitations.
- **Leaderboard** ranking completed runs by best evaluation score.
- **Reproducible** — every run is seeded.

## 🏗 Architecture

```mermaid
flowchart LR
    UI["Browser: React + TS dashboard"]
    API["FastAPI: REST API"]
    WS["FastAPI: WebSocket gateway"]
    WORKER["RQ worker: DQN trainer + Snake env"]
    DB[("PostgreSQL")]
    REDIS[("Redis: queue + pub/sub")]

    UI -->|"REST: create / list runs"| API
    UI -->|"WebSocket: live events"| WS
    API -->|"persist runs"| DB
    API -->|"enqueue job"| REDIS
    REDIS -->|"dequeue job"| WORKER
    WORKER -->|"metrics / replays / checkpoints"| DB
    WORKER -->|"publish events"| REDIS
    REDIS -->|"pub/sub fan-out"| WS
    WS -->|"stream events"| UI
```

**Data flow (text fallback, in case the diagram doesn't render):**

1. The **React dashboard** creates a run via the **FastAPI REST API**, which writes it to
   **PostgreSQL** and enqueues a job on **Redis (RQ)**.
2. The **worker** dequeues the job and trains the **DQN agent** on the **Snake env**,
   writing metrics, replays, and checkpoints to PostgreSQL.
3. As it trains, the worker **publishes live events to Redis pub/sub**.
4. The FastAPI **WebSocket gateway** subscribes to those events and **streams** them to the
   browser, which renders the live charts and game board.

See [docs/architecture.md](docs/architecture.md) for the full event flow, data model, and
design trade-offs.

## 🧰 Tech stack

| Layer        | Tech |
|--------------|------|
| Frontend     | React, TypeScript, Vite, Tailwind CSS, Recharts, Zustand, React Router |
| Backend API  | FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic |
| RL core      | PyTorch, NumPy, custom Gymnasium-style Snake env, DQN / Double DQN from scratch |
| Async / jobs | Redis, RQ (queue + pub/sub) |
| Database     | PostgreSQL |
| Infra        | Docker Compose, Makefile, GitHub Actions CI |
| Quality      | Ruff, mypy, pytest, ESLint, Prettier, tsc |

## 🧠 Why DQN for Snake

Snake has a **small discrete action space** (3 actions: straight / turn-right / turn-left) and
can be represented as a **compact 20-dimensional feature vector** (danger sensors, direction
one-hot, food direction, normalized positions, wall distances). That makes it a textbook fit
for **value-based DQN**:

- The state space is small enough that a 2-layer MLP (128→128) learns a good Q-function on CPU
  in minutes, not hours.
- No need for a pixel CNN, a replay of frames, or the variance of policy-gradient methods.
- DQN's core ideas — experience replay, a target network, epsilon-greedy exploration — are
  easy to **explain in an interview** and easy to **see working** on the live charts.

**Double DQN** is available as a one-flag variant: it decouples action *selection* (online
network) from action *evaluation* (target network) to curb DQN's overestimation bias. You
can pick it per run and A/B it against vanilla DQN on the [comparison page](#-features).

PPO and pixel-based agents are intentionally **out of scope** for the MVP (see
[Roadmap](#-roadmap)).

## 📈 How training data is generated

There is **no external dataset**. The agent generates its own data by playing:

1. The env resets deterministically from the run's `seed`.
2. The agent acts epsilon-greedily; each `(state, action, reward, next_state, done)` transition
   is stored in a 50k-capacity replay buffer.
3. Once the buffer holds ≥ 1,000 transitions, the agent samples mini-batches and minimizes the
   TD error against a periodically-synced target network.
4. Every 25 episodes it is evaluated greedily over 5 episodes; the best replay is saved.

Reward shaping (`+10` food, `-10` death, `-0.01`/step, optional `±0.1` for moving
toward/away from food) is configurable per run.

## 🚀 Quickstart

### Prerequisites
- Docker + Docker Compose (the only requirement to run the whole stack)

### Run the full stack

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
docker compose up --build
```

Then open:
- **Frontend** → http://localhost:5173
- **Backend API docs (OpenAPI)** → http://localhost:8000/docs

Create a Snake DQN run from the dashboard, watch the live metrics and board, then open the run
detail page to replay the best episode and check the leaderboard.

> On macOS/Linux you can also use the `Makefile`: `make setup && make dev`.

### Run the backend locally (without Docker)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[dev]"
# Smoke-test training (no DB/Redis required):
python -m app.rl.training.smoke
pytest
```

## 🔌 API

| Method | Path | Description |
|--------|------|-------------|
| GET    | `/health` | Service status |
| POST   | `/api/runs` | Create a run, enqueue training, return run id |
| GET    | `/api/runs` | List recent runs |
| GET    | `/api/runs/{run_id}` | Run details, config, metrics summary, replay metadata |
| POST   | `/api/runs/{run_id}/cancel` | Request safe cancellation |
| GET    | `/api/runs/{run_id}/metrics` | Full metric history for charts |
| GET    | `/api/runs/{run_id}/replay` | Best replay frames |
| GET    | `/api/runs/compare?ids=a,b` | Compare 2–4 runs (summaries + metric histories) |
| GET    | `/api/leaderboard` | Best completed runs by eval score |
| WS     | `/ws/runs/{run_id}` | Live event stream |

### Create a run

```bash
curl -X POST http://localhost:8000/api/runs \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "first-run",
    "seed": 42,
    "config": {
      "board_size": 12,
      "max_episodes": 300,
      "learning_rate": 0.001,
      "epsilon_decay_steps": 20000,
      "reward_shaping": true
    }
  }'
```

### WebSocket events

Connect to `ws://localhost:8000/ws/runs/{run_id}`. Each message is JSON `{ "type", "data" }`:

```jsonc
{ "type": "run_started",     "data": { "runId": "…" } }
{ "type": "episode_metric",  "data": { "episode": 12, "reward": 3.4, "meanReward20": 1.1,
                                       "epsilon": 0.74, "episodeLength": 58 } }
{ "type": "training_metric", "data": { "step": 4096, "loss": 0.012, "epsilon": 0.71 } }
{ "type": "game_frame",      "data": { "boardSize": 12, "snake": [[6,6]], "food": [3,9],
                                       "direction": "up", "score": 2, "episode": 12,
                                       "step": 40, "done": false } }
{ "type": "checkpoint_saved","data": { "episode": 25, "evalScore": 5.2 } }
{ "type": "run_completed",   "data": { "bestEvalScore": 7.0, "totalEpisodes": 300 } }
{ "type": "run_failed",      "data": { "error": "…" } }
{ "type": "run_cancelled",   "data": {} }
```

## 🗄 Database schema

`runs` · `metrics` · `replays` · `checkpoints` · `leaderboard_entries`. Full column-level
description in [docs/architecture.md](docs/architecture.md#database-schema). Migrations are
managed with Alembic (`backend/migrations`).

## 🖼 Screenshots

**Dashboard** — stat cards and the run launcher (idle), and the same dashboard while a run trains.

| Dashboard | Dashboard with a live run |
| :---: | :---: |
| ![RLArena dashboard](docs/assets/dashboard.png) | ![RLArena dashboard with an active training run](docs/assets/dashboard-active-run.png) |

**Live training** — reward, mean-reward, loss, epsilon, and episode length stream in over WebSockets while the Snake agent plays.

![Live training run: streaming metrics charts and the live Snake board](docs/assets/live-run.png)

**Run detail** — configuration summary and the full metric history for a single run.

![Run detail page with configuration and metric charts](docs/assets/run-detail.png)

**Best-episode replay** — replay the highest-scoring evaluation episode with play/pause, a scrubber, and speed control.

![Best-episode replay viewer](docs/assets/replay.png)

**Run history & leaderboard** — recent runs with status and duration, and completed runs ranked by greedy evaluation score.

| Recent runs | Leaderboard |
| :---: | :---: |
| ![Recent runs table](docs/assets/recent-runs.png) | ![Leaderboard ranked by evaluation score](docs/assets/leaderboard.png) |

## 📊 Metrics tracked

Reward per episode · mean reward over the last 20 episodes · training loss · epsilon ·
episode length · periodic greedy eval score · best train/eval score · total episodes/steps ·
run duration.

## 📐 Benchmarks

A reproducible, **seeded** benchmark pits a random policy against the trained DQN on
**identical board layouts** across 5 seeds. In the reference run (8×8 board, 200
episodes/seed, CPU) the trained agent reaches a mean food score of **15.8** vs **0.35** for
random (~45×). Per-seed numbers, methodology, and a reproduce command are in
[docs/benchmarks/snake-dqn-v0.1.md](docs/benchmarks/snake-dqn-v0.1.md) — that file is
**generated** by the harness, not hand-written.

```bash
cd backend && python -m app.rl.benchmark   # regenerates the report
```

## ✅ Testing

```bash
# Backend (pytest): Snake env, replay buffer, DQN shapes, API, leaderboard
make test           # or: docker compose run --rm backend pytest

# Frontend
docker compose run --rm frontend npm run typecheck
docker compose run --rm frontend npm run lint
```

CI runs lint + tests + build on every push — see [.github/workflows/ci.yml](.github/workflows/ci.yml).

## 🔐 Security

- Secrets live only in `.env` files, which are **gitignored**. Only `.env.example` files (with
  placeholders) are committed.
- No API keys are required to run the MVP.
- Training artifacts, checkpoints, and DB volumes are gitignored.

Full guidance — including a pre-push checklist and safe GitHub setup — in
[docs/security.md](docs/security.md).

## ☁️ Deployment notes

The MVP targets **local** use via Docker Compose. For a real deployment you would add a managed
Postgres + Redis, run the API behind a TLS reverse proxy, run the worker as a separate scaled
service, and inject secrets via your platform's secret manager (or GitHub Actions repository
secrets) — never via committed files. See [docs/security.md](docs/security.md).

## 🗺 Roadmap

- [x] **Double DQN** — selectable per run, comparable on the compare page.
- [ ] **Pac-Man** environment (listed as a future extension).
- [ ] Additional algorithms (Dueling DQN, PPO).
- [ ] Pixel-based observations + CNN encoder.
- [ ] Multi-run comparison view and hyperparameter sweeps.
- [ ] User auth + per-user run history.
- [ ] Cloud deployment.

## ⚠️ Limitations

- DQN on a CPU is tuned for **fast, watchable** runs, not state-of-the-art Snake scores.
- Defaults favor short runs; increase `max_episodes` for stronger agents.
- Single-node, single-worker by default; concurrent runs share one worker queue.
- The leaderboard ranks by eval score only — it is not adjusted for run length/compute.

## 📄 License

[MIT](LICENSE)
