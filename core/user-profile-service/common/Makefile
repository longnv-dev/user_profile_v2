.PHONY: help install test lint format build clean docker-base

# Default target
help:
	@echo "ADLP Common Library - Makefile Commands"
	@echo "========================================"
	@echo "  install      Install dependencies with Poetry"
	@echo "  test         Run unit tests with pytest"
	@echo "  test-cov     Run tests with coverage report"
	@echo "  lint         Run linters (ruff, mypy)"
	@echo "  format       Auto-format code with ruff"
	@echo "  build        Build wheel package (.whl)"
	@echo "  clean        Remove build artifacts"
	@echo "  docker-base  Build base Docker image"

# Install dependencies
install:
	poetry install

# Run tests
test:
	poetry run pytest tests/ -v

# Run tests with coverage
test-cov:
	poetry run pytest tests/ --cov=src/common --cov-report=html --cov-report=term

# Linting
lint:
	poetry run ruff check src/ tests/
	poetry run mypy src/

# Auto-format code
format:
	poetry run ruff check --fix src/ tests/
	poetry run ruff format src/ tests/

# Build wheel package
build:
	poetry build

# Clean build artifacts
clean:
	rm -rf dist/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf .ruff_cache/
	rm -rf htmlcov/
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Build base Docker image
docker-base:
	docker build -f Dockerfile.base -t adlp-base:latest .

# Version bump (patch)
version-patch:
	poetry version patch

# Version bump (minor)
version-minor:
	poetry version minor
