# RLArena — Architecture

RLArena turns a reinforcement-learning training loop into an observable, reproducible
product. This document covers the system topology, the live event flow, the data model,
and the key design decisions.

## System topology

```mermaid
flowchart LR
    UI["Browser: React + TS dashboard"]
    REST["FastAPI: REST /api/*"]
    WS["FastAPI: WebSocket /ws/runs/:id"]
    JOB["Worker: run_training_job (RQ)"]
    TRAIN["DQN trainer"]
    ENV["Snake env"]
    DB[("PostgreSQL")]
    REDIS[("Redis: queue + pub/sub")]

    UI -->|"REST"| REST
    UI -->|"WebSocket"| WS
    REST -->|"persist runs / metrics / replays"| DB
    REST -->|"enqueue job"| REDIS
    REDIS -->|"dequeue"| JOB
    JOB --> TRAIN
    TRAIN --> ENV
    JOB -->|"metrics / replays / checkpoints"| DB
    JOB -->|"publish events"| REDIS
    REDIS -->|"pub/sub"| WS
    WS -->|"stream events"| UI
```

> Grouping (which process each node runs in) is described in the **Components** table
> below; the flowchart is kept flat so it renders reliably on GitHub.

### Components

| Component | Responsibility |
|-----------|----------------|
| **Frontend** | Dashboard UI; launches runs, renders live charts + game board, replays, leaderboard. |
| **API** (`app/main.py`, `app/api`, `app/ws`) | REST CRUD for runs/leaderboard; WebSocket fan-out of live events. |
| **Worker** (`app/workers`) | Consumes the RQ queue; runs training; writes to DB; publishes events. |
| **RL core** (`app/rl`) | Snake env, DQN agent, replay buffer, trainer/evaluator. Infra-agnostic. |
| **PostgreSQL** | System of record for runs, metrics, replays, checkpoints, leaderboard. |
| **Redis** | Job queue (RQ) **and** pub/sub transport for the live event stream. |

## Live event flow

The trainer is decoupled from infrastructure: it emits events through a callback and
polls a cancellation callback. The worker wires those callbacks to Redis + the DB.

```mermaid
sequenceDiagram
    participant UI
    participant API
    participant DB
    participant Q as Redis
    participant W as Worker

    UI->>API: POST /api/runs with config
    API->>DB: INSERT run, status queued
    API->>Q: enqueue run_id
    API-->>UI: 201 Created with run id
    UI->>API: WS connect /ws/runs/:id
    API->>Q: subscribe run channel

    Q->>W: dequeue run_id
    W->>DB: status running, started_at
    loop each episode
      W->>Q: publish game_frame, throttled
      W->>DB: insert metric, publish episode_metric
      Note over W: every 25 episodes: eval + checkpoint + best replay
    end
    W->>DB: status completed, leaderboard entry
    W->>Q: publish run_completed
    Q-->>API: event
    API-->>UI: forward event
```

### Event types (`app/rl/training/events.py`)

`run_started` · `episode_metric` · `training_metric` · `game_frame` ·
`checkpoint_saved` · `run_completed` · `run_failed` · `run_cancelled`

Event payloads are JSON `{ "type", "data" }` with **camelCase** data keys. To keep the
socket cheap, `game_frame` is throttled (every N env steps) and high-frequency
`training_metric` / `game_frame` events are streamed but **not** persisted — only
`episode_metric` and `checkpoint_saved` hit the database.

### Cancellation

`POST /api/runs/:id/cancel` sets `status = cancelling`. The trainer calls
`should_cancel()` at every episode boundary and every N steps within an episode; the
worker resolves that to a fresh DB read of the run status, then exits cleanly and marks
the run `cancelled`.

### Run comparison & model cards

`GET /api/runs/compare?ids=<id>,<id>` returns 2–4 runs bundled with their full metric
histories in one typed response (`RunComparison`), so the frontend can overlay training
curves and tabulate final metrics in a single round-trip. It reuses the same persisted
`metrics` rows that power the per-run charts — no extra storage or recomputation.

Each run also exposes a **model card** on its detail page: a compact, honest spec
(algorithm, observation/action spaces, hyperparameters, results, and limitations) built
entirely from the run's own `config_json` and recorded results.

**Why this matters for reproducible ML experiments:** a result is only meaningful if you
can compare it against alternatives and know exactly how it was produced. Run comparison
makes the effect of a hyperparameter change visible at a glance, and model cards make every
run self-describing and seed-reproducible — turning ad-hoc training into trackable,
auditable experiments.

## Database schema

```mermaid
erDiagram
    runs ||--o{ metrics : has
    runs ||--o{ replays : has
    runs ||--o{ checkpoints : has
    runs ||--o{ leaderboard_entries : has

    runs {
      uuid id PK
      string name
      string game
      string algorithm
      enum status
      int seed
      jsonb config_json
      float best_eval_score
      float best_train_score
      int total_episodes
      int total_steps
      timestamptz created_at
      timestamptz started_at
      timestamptz completed_at
      text error_message
    }
    metrics {
      bigint id PK
      uuid run_id FK
      int episode
      int step
      float reward
      float mean_reward_20
      float loss
      float epsilon
      int episode_length
      float eval_score
      timestamptz created_at
    }
    replays {
      uuid id PK
      uuid run_id FK
      int episode
      float score
      jsonb frames_json
      timestamptz created_at
    }
    checkpoints {
      uuid id PK
      uuid run_id FK
      string path
      int episode
      float eval_score
      timestamptz created_at
    }
    leaderboard_entries {
      uuid id PK
      uuid run_id FK
      string game
      string algorithm
      float score
      timestamptz created_at
    }
```

Migrations are managed with Alembic (`backend/migrations`). JSON columns use `JSONB` on
Postgres (via a SQLAlchemy variant) and plain `JSON` on SQLite, which lets the test suite
run on an in-memory SQLite database without a Postgres dependency.

## RL design

- **Observation**: a 20-dim feature vector (danger sensors, heading one-hot, food
  direction, normalized positions, wall distances) — not pixels — so a small MLP learns
  fast on CPU.
- **Agent**: DQN from scratch — experience replay (50k), a target network synced every
  500 gradient steps, epsilon-greedy with linear decay, Huber loss, gradient clipping.
- **Double DQN**: an optional per-run flag (`config.double_dqn`) that selects the next
  action with the online network and evaluates it with the target network, reducing DQN's
  overestimation bias. The run's `algorithm` is recorded as `dqn` or `double_dqn` so runs
  are distinguishable on the leaderboard and comparison page.
- **Why DQN**: small discrete action space (3) + compact state → value-based learning is
  the right, explainable fit. PPO / pixel CNNs are deferred (see the roadmap).

See [README](../README.md) for the full rationale and the data-generation story.

## Design decisions & trade-offs

- **Sync SQLAlchemy + async only at the WS edge.** RQ workers are synchronous, so the
  service layer is sync; only the WebSocket layer (which reads Redis pub/sub) is async.
  This keeps the async surface tiny.
- **Trainer is infra-agnostic.** All side effects go through callbacks, so the same loop
  powers the no-dependency smoke test and the production worker — and is trivially
  unit-testable.
- **Redis does double duty** as the job queue and the event bus, avoiding an extra
  broker for the MVP.
- **Best replay is stored as JSON frames** (not re-simulated) so the frontend replay is a
  faithful copy of the exact episode that scored highest.
