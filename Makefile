.PHONY: install-backend install-frontend lint-backend test-backend type-backend lint-frontend test-frontend type-frontend build-frontend docker-up docker-down backend frontend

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

type-frontend:
	cd frontend && npm run typecheck

test-frontend:
	cd frontend && npm test

build-frontend:
	cd frontend && npm run build

backend:
	cd backend && uvicorn forexbot.interfaces.api.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev

docker-up:
	docker compose up --build

docker-down:
	docker compose down -v

