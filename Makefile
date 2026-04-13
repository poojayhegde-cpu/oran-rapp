.PHONY: help install dev run test format lint type-check docker-build docker-run clean

help:
	@echo "O-RAN rApp - Available Commands"
	@echo "================================"
	@echo "make install        - Install dependencies"
	@echo "make dev            - Install dev dependencies"
	@echo "make run            - Run the application"
	@echo "make test           - Run tests"
	@echo "make format         - Format code with black"
	@echo "make lint           - Lint code with ruff"
	@echo "make type-check     - Type check with mypy"
	@echo "make clean          - Clean cache/temp files"
	@echo "make docker-build   - Build Docker image"
	@echo "make docker-run     - Run Docker container"

install:
	pip install -r requirements.txt

dev:
	pip install -r requirements.txt
	pip install pytest pytest-cov pytest-asyncio black ruff mypy httpx

run:
	python -m src.main

test:
	pytest tests/ -v

test-cov:
	pytest tests/ -v --cov=src

format:
	black src/ tests/

lint:
	ruff check src/ tests/

type-check:
	mypy src/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +

docker-build:
	docker build -f docker/Dockerfile -t oran-rapp:latest .

docker-run:
	docker-compose -f docker/docker-compose.yml up

docker-down:
	docker-compose -f docker/docker-compose.yml down
