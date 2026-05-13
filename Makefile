.PHONY: install install-backend install-frontend lint lint-backend test test-backend typecheck type-backend lint-frontend test-frontend type-frontend frontend-build build-frontend docker-up docker-down migrate seed backtest-demo ci backend frontend

install: install-backend install-frontend

install-backend:
	cd backend && python -m pip install -e ".[dev]"

install-frontend:
	cd frontend && npm install

lint-backend:
	cd backend && ruff check forexbot tests && black --check forexbot tests

type-backend:
	cd backend && mypy forexbot

test-backend:
	cd backend && pytest --cov=forexbot --cov-report=term-missing

lint-frontend:
	cd frontend && npm run lint && npm run format:check

lint: lint-backend lint-frontend

type-frontend:
	cd frontend && npm run typecheck

typecheck: type-backend type-frontend

test-frontend:
	cd frontend && npm test

test: test-backend test-frontend

build-frontend:
	cd frontend && npm run build

frontend-build: build-frontend

migrate:
	cd backend && alembic upgrade head

seed:
	cd backend && python -m forexbot.interfaces.cli validate-data --symbol EUR_USD --timeframe M1

backtest-demo:
	cd backend && python -m forexbot.interfaces.cli backtest --strategy baseline_buy_hold --symbol EUR_USD --timeframe M1 --from 2024-01-02 --to 2024-01-03

ci: lint typecheck test frontend-build

backend:
	cd backend && uvicorn forexbot.interfaces.api.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev

docker-up:
	docker compose up --build

docker-down:
	docker compose down -v

