# Load MONGO_ROOT_USER / MONGO_ROOT_PASSWORD / MONGO_PORT from .env (if it exists).
-include .env
export

MONGOSH = docker compose exec mongo mongosh --quiet \
	-u "$(MONGO_ROOT_USER)" -p "$(MONGO_ROOT_PASSWORD)" --authenticationDatabase admin movies

.PHONY: help setup up down reset seed shell exercises logs test check

help: ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

setup: ## One-time: install Python deps, create .env with a random password, pull the image
	uv sync
	@if [ ! -f .env ]; then \
		pw=$$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n'); \
		sed "s/^MONGO_ROOT_PASSWORD=.*/MONGO_ROOT_PASSWORD=$$pw/" .env.example > .env; \
		chmod 600 .env; \
		echo "Created .env with a random password"; \
	fi
	docker compose pull

up: ## Start MongoDB and wait until it is healthy
	docker compose up -d --wait

down: ## Stop MongoDB (data is kept)
	docker compose down

reset: ## Delete ALL data, start fresh and re-seed
	docker compose down -v
	$(MAKE) seed

seed: up ## (Re)load the movies and users collections
	uv run seed

shell: ## Open mongosh on the movies database
	@$(MONGOSH)

exercises: ## Run every query in exercises/movies.mongosh.js and print the results
	@docker compose exec -T mongo mongosh --quiet \
		-u "$(MONGO_ROOT_USER)" -p "$(MONGO_ROOT_PASSWORD)" --authenticationDatabase admin \
		movies /exercises/movies.mongosh.js

logs: ## Follow MongoDB logs
	docker compose logs -f mongo

test: ## Run pytest against the running database
	uv run pytest

check: ## Lint, format check and strict type check
	uv run ruff check
	uv run ruff format --check
	uv run mypy

.DEFAULT_GOAL := help
