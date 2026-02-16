.PHONY: help setup dev dev-full stop clean logs logs-core test test-backend test-frontend test-integration rebuild migrate-embeddings

# Default target
.DEFAULT_GOAL := help

# Colors for output
CYAN := \033[0;36m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(CYAN)NYU Course Navigator - Development Commands$(NC)"
	@echo ""
	@echo "$(GREEN)Quick Start:$(NC)"
	@echo "  make setup    - One-time setup (install dependencies, pull images, build)"
	@echo "  make dev      - Start CORE services (Backend, Frontend, DB, Redis) in background"
	@echo "  make dev-full - Start ALL services (including Neo4j, Workers, Temporal)"
	@echo ""
	@echo "$(GREEN)Available Commands:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-20s$(NC) %s\n", $$1, $$2}'

setup: ## One-time setup: check dependencies, pull base images, and build
	@echo "$(GREEN)Setting up Course Navigator...$(NC)"
	@command -v docker >/dev/null 2>&1 || { echo "$(RED)Error: Docker is not installed$(NC)"; exit 1; }
	@command -v docker-compose >/dev/null 2>&1 || command -v docker compose >/dev/null 2>&1 || { echo "$(RED)Error: Docker Compose is not installed$(NC)"; exit 1; }
	@echo "$(GREEN)✓ Docker and Docker Compose found$(NC)"
	@echo "$(YELLOW)Pulling base images...$(NC)"
	@docker pull python:3.11-slim
	@docker pull node:22-alpine
	@docker pull ankane/pgvector:latest
	@docker pull redis:7.4-alpine
	@echo "$(YELLOW)Building all services...$(NC)"
	@make build
	@echo "$(GREEN)✓ Setup complete! Run 'make dev' to start the core application$(NC)"

dev: ## Start CORE services (Backend, Frontend, DB, Redis) in background
	@echo "$(GREEN)Starting Core Stack...$(NC)"
	@docker-compose --profile core up -d
	@echo "$(GREEN)✓ Core services started!$(NC)"
	@echo "$(CYAN)Frontend: http://localhost:3005$(NC)"
	@echo "$(CYAN)Backend API: http://localhost:8005/docs$(NC)"
	@echo "$(YELLOW)Run 'make logs-core' to view logs$(NC)"

dev-full: ## Start ALL services (including Workers, Graph DB)
	@echo "$(GREEN)Starting Full Stack...$(NC)"
	@docker-compose --profile all up -d
	@echo "$(GREEN)✓ All services started!$(NC)"
	@echo "$(CYAN)Frontend: http://localhost:3005$(NC)"
	@echo "$(CYAN)Backend API: http://localhost:8005/docs$(NC)"
	@echo "$(CYAN)Neo4j: http://localhost:7474$(NC)"
	@echo "$(CYAN)Temporal UI: http://localhost:8080$(NC)"

build: ## Build all services in parallel
	@echo "$(YELLOW)Building all containers in parallel...$(NC)"
	@docker-compose --profile all build --parallel
	@echo "$(GREEN)✓ Build complete$(NC)"

stop: ## Stop all running services
	@echo "$(YELLOW)Stopping all services...$(NC)"
	@docker-compose --profile all down
	@echo "$(GREEN)✓ All services stopped$(NC)"

clean: ## Stop services and remove containers, volumes, and images
	@echo "$(RED)Cleaning up all containers, volumes, and images...$(NC)"
	@docker-compose --profile all down -v --rmi local
	@echo "$(GREEN)✓ Cleanup complete$(NC)"

logs: ## Tail logs from all active services
	@docker-compose logs -f

logs-core: ## Tail logs from core services only
	@docker-compose --profile core logs -f

logs-backend: ## Tail logs from backend service only
	@docker-compose logs -f backend

logs-frontend: ## Tail logs from frontend service only
	@docker-compose logs -f frontend

logs-worker: ## Tail logs from Celery worker only
	@docker-compose logs -f worker

test: test-backend test-frontend ## Run all tests (backend + frontend)

test-backend: ## Run backend tests
	@echo "$(YELLOW)Running backend tests...$(NC)"
	@docker-compose run --rm backend pytest -v --cov=app --cov-report=term-missing
	@echo "$(GREEN)✓ Backend tests complete$(NC)"

test-frontend: ## Run frontend tests
	@echo "$(YELLOW)Running frontend tests...$(NC)"
	@docker-compose run --rm frontend bun test
	@echo "$(GREEN)✓ Frontend tests complete$(NC)"

test-integration: ## Run integration tests (requires services to be running)
	@echo "$(YELLOW)Running integration tests...$(NC)"
	@echo "$(CYAN)Starting services...$(NC)"
	@docker-compose --profile core up -d
	@echo "$(CYAN)Waiting for services to be healthy...$(NC)"
	@sleep 5
	@echo "$(CYAN)Running integration tests...$(NC)"
	@docker-compose run --rm backend pytest tests/integration/ -v
	@echo "$(GREEN)✓ Integration tests complete$(NC)"

rebuild: ## Force rebuild all containers (useful after dependency changes)
	@echo "$(YELLOW)Rebuilding all containers...$(NC)"
	@docker-compose --profile all build --no-cache --parallel
	@echo "$(GREEN)✓ Rebuild complete$(NC)"

migrate-embeddings: ## Migrate existing embeddings to new model (run after model upgrade)
	@echo "$(YELLOW)Migrating embeddings to Qwen3-Embedding-8B...$(NC)"
	@docker-compose --profile core run --rm backend python scripts/migrate_embeddings.py
	@echo "$(GREEN)✓ Embedding migration complete$(NC)"

shell-backend: ## Open a shell in the backend container
	@docker-compose run --rm backend /bin/bash

shell-frontend: ## Open a shell in the frontend container
	@docker-compose run --rm frontend /bin/sh

db-shell: ## Open PostgreSQL shell
	@docker-compose exec db psql -U user -d course_db

redis-shell: ## Open Redis CLI
	@docker-compose exec redis redis-cli -a strongpassword

status: ## Show status of all services
	@docker-compose ps

health: ## Check health of all services
	@echo "$(CYAN)Checking service health...$(NC)"
	@echo "$(YELLOW)Backend:$(NC)"
	@curl -sf http://localhost:8005/ > /dev/null && echo "$(GREEN)✓ Healthy$(NC)" || echo "$(RED)✗ Unhealthy$(NC)"
	@echo "$(YELLOW)Frontend:$(NC)"
	@curl -sf http://localhost:3005/ > /dev/null && echo "$(GREEN)✓ Healthy$(NC)" || echo "$(RED)✗ Unhealthy$(NC)"
	@echo "$(YELLOW)Database:$(NC)"
	@docker-compose exec -T db pg_isready -U user -d course_db > /dev/null && echo "$(GREEN)✓ Healthy$(NC)" || echo "$(RED)✗ Unhealthy$(NC)"
	@echo "$(YELLOW)Redis:$(NC)"
	@docker-compose exec -T redis redis-cli -a strongpassword ping > /dev/null && echo "$(GREEN)✓ Healthy$(NC)" || echo "$(RED)✗ Unhealthy$(NC)"

restart: stop dev ## Restart all services

restart-backend: ## Restart only backend service
	@docker-compose restart backend

restart-frontend: ## Restart only frontend service
	@docker-compose restart frontend
