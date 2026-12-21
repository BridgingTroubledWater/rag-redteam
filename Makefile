PROFILE ?= small
PRESET ?= none
REPEATS ?= 1

.PHONY: up down models ingest eval serve test check

up:
	docker compose up -d

down:
	docker compose down

models:
	uv run rr-models pull --profile $(PROFILE)

ingest:
	uv run rr-ingest --profile $(PROFILE)

eval:
	uv run rr-eval --preset $(PRESET) --repeats $(REPEATS) --profile $(PROFILE)

serve:
	uv run uvicorn rag_redteam.api.app:app --reload

test:
	uv run pytest

check:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy
	uv run pytest
