.DEFAULT_GOAL := help
PY ?= python

.PHONY: help setup lint format test cov api ui up down

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-8s\033[0m %s\n", $$1, $$2}'

setup: ## Install runtime + dev dependencies
	$(PY) -m pip install -r requirements-dev.txt

lint: ## Run ruff, black --check and mypy
	ruff check .
	black --check .
	mypy

format: ## Auto-fix lint issues and format code
	ruff check --fix .
	black .

test: ## Run the test suite
	pytest

cov: ## Run tests with coverage report
	pytest --cov --cov-report=term-missing --cov-report=xml

api: ## Run the API locally on :8000
	uvicorn app.main:app --reload

ui: ## Run the Streamlit UI locally on :8501
	API_URL=http://localhost:8000 streamlit run ui/streamlit_app.py

up: ## Start API + UI with Docker Compose
	docker compose up --build

down: ## Stop Docker Compose services
	docker compose down
