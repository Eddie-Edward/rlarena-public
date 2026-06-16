# RLArena — Security & Safe GitHub Setup

This project is built to be safe to push to a public or private GitHub repo. No secrets
are committed, and nothing sensitive is required to run the MVP.

## What is (and isn't) committed

| Committed | Never committed (gitignored) |
|-----------|------------------------------|
| `.env.example` files with **placeholders** | `.env`, `.env.local`, any real `.env.*` |
| Source, tests, docs, Dockerfiles, CI | Training artifacts (`backend/artifacts/`), checkpoints (`*.pt`) |
| `docker-compose.yml`, `Makefile` | Database/Redis volumes (`postgres_data/`, `redis_data/`) |
| | Local databases (`*.sqlite`, `*.db`), logs |

The root [`.gitignore`](../.gitignore) enforces this, including the rule
`!.env.example` so only the templates are tracked.

## Secrets policy

1. **Never hardcode** secrets, API keys, tokens, or passwords in source, configs, or
   `.mcp.json`. There are none in this repository.
2. Local configuration lives in `.env` files created by copying the `.env.example`
   templates. These are gitignored.
3. The default `POSTGRES_PASSWORD` in `.env.example` is an obvious placeholder
   (`..._change_me`). Change it for anything beyond local development.
4. The MVP requires **no external/paid API keys** to run.
5. Deployment secrets (if you deploy) belong in your platform's secret manager or
   **GitHub Actions repository secrets** — never in committed files. CI here needs no
   secrets.

## Application-level notes

- **CORS** is restricted to `BACKEND_CORS_ORIGINS` (defaults to the local frontend).
- **Input validation**: run configuration is validated by Pydantic with bounded ranges
  and `extra="forbid"`, so the API rejects unknown or out-of-range hyperparameters
  instead of forwarding arbitrary values into training.
- **No code execution from user input**: the only user input is a constrained numeric
  config; there is no eval/exec path.
- This is a portfolio MVP: there is **no authentication**. Do not expose it to the public
  internet without adding auth and a TLS reverse proxy (see the roadmap).

## Pre-push checklist

```bash
# 1. Confirm no real env files are staged (should print nothing):
git status --porcelain | grep -E '\.env($|\.)' | grep -v '\.env\.example' || echo "OK: no .env files"

# 2. Confirm artifacts/checkpoints are ignored (should print nothing):
git status --porcelain | grep -E 'artifacts/|\.pt$|\.sqlite$' || echo "OK: no artifacts"

# 3. Run the tests:
cd backend && pytest && cd ..

# 4. (Optional) Run a local secret scan if you have a tool installed, e.g.:
#    gitleaks detect --no-banner     # https://github.com/gitleaks/gitleaks
#    trufflehog filesystem .
```

## Safe GitHub setup

1. **Create the repo** on GitHub (private recommended for a portfolio in progress).
2. **Verify `.env` is ignored** — see the checklist above.
3. **Run the tests** and make sure they pass.
4. **Run a local secret scan** if a tool is available (gitleaks/trufflehog).
5. **Commit only safe files.**
6. **Push.** If (and only if) the GitHub CLI is already authenticated locally
   (`gh auth status` succeeds), you can create and push in one step:

   ```bash
   gh repo create rlarena --private --source=. --remote=origin --push
   ```

   Otherwise, do it manually:

   ```bash
   git init
   git add .
   git commit -m "Initial commit: RLArena MVP"
   git branch -M main
   git remote add origin https://github.com/<you>/rlarena.git
   git push -u origin main
   ```

7. **Enable GitHub secret scanning + push protection** in the repository settings
   (Settings → Code security and analysis) if your plan allows it.
8. **Add deployment secrets** only via GitHub Actions repository secrets, never in files.

## MCP note

This repo does **not** ship a credentialed MCP server. An optional, **local-only**,
non-sensitive helper MCP lives under [`tools/rlarena-mcp/`](../tools/rlarena-mcp/); it
exposes read-only helper commands and stores no credentials. Do not add a GitHub/token
MCP server or place any token in `.mcp.json`.
