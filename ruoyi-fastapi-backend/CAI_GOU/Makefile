UV ?= python -m uv
COMPOSE ?= docker compose --file docker-compose.yml

.PHONY: dev lint migrate infra infra-stop infra-status docker-app

dev:
	$(UV) run uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 19080

lint:
	$(UV) run ruff check backend

migrate:
	$(UV) run alembic upgrade head

infra:
	$(COMPOSE) up -d db auth_db redis

infra-stop:
	$(COMPOSE) stop db auth_db redis

infra-status:
	$(COMPOSE) ps

docker-app:
	$(COMPOSE) --profile app up --build
