# ---------------------------------------------------------------------------
# RLArena developer commands. Run `make help` for a list.
# These wrap docker compose for the common workflows.
# ---------------------------------------------------------------------------
.DEFAULT_GOAL := help
COMPOSE := docker compose

.PHONY: help setup dev down logs test lint typecheck migrate train-smoke clean-artifacts fmt

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

setup: ## Copy env example files (does not overwrite existing .env files)
	@[ -f .env ] || cp .env.example .env
	@[ -f backend/.env ] || cp backend/.env.example backend/.env
	@[ -f frontend/.env ] || cp frontend/.env.example frontend/.env
	@echo "Env files ready. Edit them as needed, then run 'make dev'."

dev: ## Build and start the full stack
	$(COMPOSE) up --build

down: ## Stop the stack and remove containers
	$(COMPOSE) down

logs: ## Tail logs from all services
	$(COMPOSE) logs -f --tail=100

test: ## Run the backend test suite
	$(COMPOSE) run --rm backend pytest -q

lint: ## Lint backend (ruff) and frontend (eslint)
	$(COMPOSE) run --rm backend ruff check .
	$(COMPOSE) run --rm frontend npm run lint

typecheck: ## Type-check backend (mypy) and frontend (tsc)
	$(COMPOSE) run --rm backend mypy app
	$(COMPOSE) run --rm frontend npm run typecheck

fmt: ## Auto-format backend with ruff
	$(COMPOSE) run --rm backend ruff format .

migrate: ## Apply database migrations
	$(COMPOSE) run --rm backend alembic upgrade head

train-smoke: ## Run a short local training smoke test (no DB/Redis required)
	$(COMPOSE) run --rm backend python -m app.rl.training.smoke

benchmark: ## Regenerate docs/benchmarks/snake-dqn-v0.1.md (needs local backend env: torch + pip install -e backend)
	cd backend && python -m app.rl.benchmark

clean-artifacts: ## Remove local training artifacts (checkpoints, replays)
	rm -rf backend/artifacts/* && echo "Artifacts cleared."
