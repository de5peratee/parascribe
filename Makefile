.PHONY: dev api web build seed test lint up down logs

# API with reload. Run the frontend separately with `make web`.
dev: api

api:
	uvicorn app.main:app --reload --app-dir backend

web:
	npm --prefix frontend run dev

build:
	npm --prefix frontend run build

seed:
	python scripts/seed_demo.py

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
