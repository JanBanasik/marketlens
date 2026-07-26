SHELL := /bin/bash
UV_CACHE_DIR ?= /tmp/marketlens-uv-cache

.PHONY: install dev-api dev-web dev test lint typecheck build generate-types docker-up docker-down

install:
	UV_CACHE_DIR=$(UV_CACHE_DIR) uv sync
	npm --prefix apps/web ci

dev-api:
	PYTHONPATH=.:packages UV_CACHE_DIR=$(UV_CACHE_DIR) uv run uvicorn apps.api.main:app --reload --host 0.0.0.0 --port 8000

dev-web:
	npm --prefix apps/web run dev

dev:
	@trap 'kill 0' INT TERM EXIT; $(MAKE) dev-api & $(MAKE) dev-web & wait

test:
	PYTHONPATH=.:packages UV_CACHE_DIR=$(UV_CACHE_DIR) uv run pytest tests -q
	npm --prefix apps/web run test

lint:
	UV_CACHE_DIR=$(UV_CACHE_DIR) uv run ruff check apps packages tests scripts
	npm --prefix apps/web run lint

typecheck:
	UV_CACHE_DIR=$(UV_CACHE_DIR) uv run mypy apps packages/marketlens
	npm --prefix apps/web run typecheck

build:
	npm --prefix apps/web run build

generate-types:
	PYTHONPATH=. UV_CACHE_DIR=$(UV_CACHE_DIR) uv run python scripts/export_openapi.py
	npm --prefix apps/web run generate:types

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

