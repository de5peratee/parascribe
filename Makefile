.PHONY: dev test lint up down logs

dev:
	uvicorn app.main:app --reload --app-dir backend

test:
	pytest

lint:
	ruff check backend

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f api worker
