# RLArena — Claude Handoff

A portable handoff so development can continue on any machine (or in a fresh Claude Code
session). Claude Code's auto-memory is **machine-local and not shared across computers**,
so this committed file is the source of truth for continuing the project elsewhere.

- **Repo:** https://github.com/Eddie-Edward/rlarena (private)
- **Default branch:** `main`

## Current status

RLArena MVP is built, pushed to GitHub, and runs locally with Docker Compose.

### What is already working
- React + TypeScript frontend at http://localhost:5173
- FastAPI backend at http://localhost:8000, OpenAPI docs at http://localhost:8000/docs
- `/health` returns ok; the dashboard shows a live **API online** badge
- Docker Compose runs all five services: postgres, redis, backend, worker, frontend
- Snake DQN training runs complete successfully (ran 50- and 300-episode runs)
- Live metrics + live Snake board stream over WebSockets
- Run history, run detail page, best-episode replay, and leaderboard all work
- Best eval score observed locally so far: **15.0** (seed/board dependent — not a benchmark)

### Fixes already done
- `BACKEND_CORS_ORIGINS` env parsing: use JSON-array form in the `.env` files, e.g.
  `BACKEND_CORS_ORIGINS=["http://localhost:5173"]`.
- README architecture diagram simplified to a flat, GitHub-safe Mermaid flowchart; the
  `docs/architecture.md` diagrams were de-risked (no HTML `<br/>`, no subgraphs).

## Continue development on another computer

### 1. Install tooling (Windows / PowerShell)

```powershell
winget install Git.Git
winget install OpenJS.NodeJS.LTS
winget install GitHub.cli
```

Install **Docker Desktop** manually if winget is troublesome, then start it and wait until
it reports "running". Authenticate GitHub: `gh auth login` (GitHub.com → HTTPS → browser).

### 2. Clone the repo

```powershell
cd "C:\Users\<you>\Projects"
gh repo clone Eddie-Edward/rlarena
cd rlarena
```

### 3. Create local env files (these are gitignored — never commit them)

```powershell
Copy-Item .env.example .env
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

On macOS/Linux use `cp` instead of `Copy-Item` (or run `make setup`).

### 4. Run the whole stack

```powershell
docker compose up --build
```

Open http://localhost:5173 and http://localhost:8000/docs.

> Old training runs from another machine will **not** appear here — they live in that
> machine's Postgres/Docker volume. GitHub stores the code, not local DB data. This is
> expected.

## Testing commands

Backend (from `backend/`):

```powershell
python -m app.rl.training.smoke   # trains briefly; should beat a random policy
pytest
ruff check .
ruff format --check .
mypy app
```

Frontend (from `frontend/`):

```powershell
npm install        # or npm.cmd install on Windows
npm run build      # tsc typecheck + vite build
npm run lint
```

Full stack: `docker compose up --build`.

## What NOT to commit

- `.env`, `backend/.env`, `frontend/.env`
- `frontend/node_modules`
- `backend/artifacts/` and any `checkpoints/`
- trained model files (`*.pt`, `*.pth`, `*.ckpt`)
- local Docker volumes (`postgres_data/`, `redis_data/`)
- local databases (`*.db`, `*.sqlite`)

All of the above are already covered by [`.gitignore`](../.gitignore). Verify with:

```bash
git check-ignore .env backend/.env frontend/.env frontend/node_modules backend/artifacts
```

## Next priorities (polish, not new features)

1. Record real screenshots + demo GIF and embed them in the README. Exact flow, settings,
   and filenames are in [docs/demo-script.md](demo-script.md). Save assets under
   `docs/assets/`.
2. Manually verify the run detail page, metrics charts, replay viewer, and leaderboard in
   the browser end-to-end.
3. Keep the README/architecture diagrams rendering correctly on GitHub after any edits.

### Optional, later (out of current scope — do not start without asking)
Multi-run comparison, Double/Dueling DQN, richer replay controls, downloadable run JSON,
run deletion/reset, public deployment.

## Project goal

Turn this working MVP into a polished, public-ready GitHub/resume project: clean README,
strong screenshots and demo GIF, clear architecture story for interviews — without adding
major new features.

## Suggested first prompt for a fresh Claude Code session

```text
Read @docs/claude-handoff.md, @README.md, @docs/architecture.md, and @docs/security.md.

Continue polishing RLArena from the current pushed MVP. Do NOT add major features
(no Pac-Man, PPO, auth, or deployment). Focus on:
1. README rendering + polish
2. screenshots/demo GIF workflow
3. verifying run detail, metrics, replay, and leaderboard in the browser
4. docs improvements only where needed
5. keeping secrets/artifacts out of git

Before editing, summarize the current state and propose a short plan.
```
