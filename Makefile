.PHONY: help build up down logs clean test lint format

help:
	@echo "Autonomous Trading System - Make Commands"
	@echo ""
	@echo "Usage:"
	@echo "  make build       Build Docker images"
	@echo "  make up          Start all services"
	@echo "  make down        Stop all services"
	@echo "  make logs        View logs"
	@echo "  make clean       Remove all containers and volumes"
	@echo "  make test        Run tests"
	@echo "  make lint        Run linters"
	@echo "  make format      Format code"
	@echo "  make health      Check service health"

build:
	docker compose build

up:
	docker compose up -d
	@echo "Waiting for services to start..."
	@sleep 10
	@make health

down:
	docker compose down

logs:
	docker compose logs -f

clean:
	docker compose down -v
	rm -rf __pycache__ .pytest_cache .coverage htmlcov

test:
	pytest tests/ -v --cov=src

lint:
	flake8 src/ tests/
	mypy src/

format:
	black src/ tests/
	isort src/ tests/

health:
	@echo "Checking service health..."
	@curl -f http://localhost:8000/health || echo "API not ready"
	@curl -f http://localhost:9090/-/healthy || echo "Prometheus not ready"
	@curl -f http://localhost:3000/api/health || echo "Grafana not ready"
