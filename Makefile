# SPDX-License-Identifier: GPL-3.0-or-later

VENV := .venv
BIN := $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin,)
PYTHON := $(if $(BIN),$(BIN)/python,python3)
RUFF := $(if $(BIN),$(BIN)/ruff,ruff)
MYPY := $(if $(BIN),$(BIN)/mypy,mypy)
PYTEST := $(if $(BIN),$(BIN)/pytest,pytest)

.PHONY: help venv format lint typecheck test cov check install uninstall clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z_-]+:.*## / {printf "  %-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

venv: ## Create local virtual environment and install dev dependencies
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip
	$(VENV)/bin/pip install -e ".[dev]"

format: ## Format Python code with ruff
	$(RUFF) format src tests scripts

lint: ## Run ruff linter and formatting check
	$(RUFF) check src tests scripts
	$(RUFF) format --check src tests scripts

typecheck: ## Run strict static type checking with mypy
	$(MYPY) src tests scripts

test: ## Run test suite with pytest
	$(PYTEST)

cov: ## Run test suite with branch coverage report
	$(PYTEST) --cov=accent_hold --cov-report=term-missing

check: lint typecheck cov ## Run all quality checks (lint, typecheck, tests with coverage)

install: ## Install IBus engine and/or GNOME extension (implemented in Phase 2+)
	@echo "Install target will be implemented in Phase 2 (IBus engine) and Phase 4 (GNOME Shell extension)."

uninstall: ## Uninstall IBus engine and restore user configuration (implemented in Phase 2+)
	@echo "Uninstall target will be implemented in Phase 2 (IBus engine) and Phase 4 (GNOME Shell extension)."

clean: ## Remove build, test, and cache artifacts
	rm -rf build dist *.egg-info .pytest_cache .mypy_cache .ruff_cache .hypothesis .coverage htmlcov coverage.xml
