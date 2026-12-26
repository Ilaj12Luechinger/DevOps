
.PHONY: help install run test lint fmt cov build up down clean

help: 
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

install:
	pip install -r requirements-dev.txt

run:
	flask --app wsgi run --debug --port 8000

test:
	pytest

cov:
	pytest --cov=app --cov-report=term-missing

lint:
	ruff check .
	ruff format --check .

fmt:
	ruff check --fix .
	ruff format .

build:
	docker build --build-arg APP_VERSION=$(TAG) -t $(IMAGE):$(TAG) .

up:
	docker compose up --build

down:
	docker compose down

clean:
	rm -rf .pytest_cache .ruff_cache .coverage htmlcov
	find . -name __pycache__ -type d -exec rm -rf {} +
