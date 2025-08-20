# Mako Project Makefile

.PHONY: help install test lint format clean config-validate config-test

# Default target
help:
	@echo "Mako Project - Available targets:"
	@echo "  install          Install dependencies using uv"
	@echo "  test             Run all tests"
	@echo "  lint             Run linting checks"
	@echo "  format           Format code"
	@echo "  clean            Clean build artifacts"
	@echo "  config-validate  Validate configuration examples"
	@echo "  config-test      Run configuration validation tests"
	@echo "  config-check     Quick configuration check"

# Installation
install:
	uv sync --dev

# Testing
test:
	uv run python -m pytest tests/ -v

test-unit:
	uv run python -m pytest tests/ -m unit -v

test-integration:
	uv run python -m pytest tests/ -m integration -v

# Configuration validation targets
config-validate:
	@echo "Running configuration validation..."
	uv run python scripts/config_validator.py --verbose
	@echo "Configuration validation completed."

config-test:
	@echo "Running configuration validation tests..."
	uv run python -m pytest tests/test_config_examples_validation.py -v
	@echo "Configuration tests completed."

config-check:
	@echo "Quick configuration check..."
	python scripts/validate_config_examples.py --check-only files --verbose
	@echo "Configuration check completed."

config-full:
	@echo "Running comprehensive configuration validation..."
	python scripts/validate_config_examples.py --verbose
	@echo "Comprehensive configuration validation completed."

# Linting and formatting
lint:
	uv run ruff check src/ tests/
	uv run mypy src/

format:
	uv run ruff format src/ tests/
	uv run ruff check --fix src/ tests/

# Cleanup
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.coverage" -delete
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf dist/
	rm -rf build/
	rm -rf *.egg-info/

# Development setup
dev-setup: install
	@echo "Setting up development environment..."
	uv run pre-commit install
	@echo "Development environment ready!"

# CI simulation
ci-config:
	@echo "Simulating CI configuration validation pipeline..."
	$(MAKE) config-check
	$(MAKE) config-validate
	$(MAKE) config-test
	$(MAKE) config-full
	@echo "CI configuration validation simulation completed!"