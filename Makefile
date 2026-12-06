# SPDX-License-Identifier: GPL-3.0-or-later

VENV := .venv
BIN := $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin,)
PYTHON := $(if $(BIN),$(BIN)/python,python3)
RUFF := $(if $(BIN),$(BIN)/ruff,ruff)
MYPY := $(if $(BIN),$(BIN)/mypy,mypy)
PYTEST := $(if $(BIN),$(BIN)/pytest,pytest)

.PHONY: help venv format lint lint-js typecheck test test-js cov check dist install install-extension uninstall clean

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

lint-js: ## Run ESLint on GNOME Shell extension (if installed)
	@if [ -x node_modules/.bin/eslint ]; then npm run lint:extension; else echo "Skipping ESLint (run 'npm install' to enable)"; fi

typecheck: ## Run strict static type checking with mypy
	$(MYPY) src tests scripts

test: ## Run test suite with pytest
	$(PYTEST)

test-js: ## Run pure Node.js unit tests for GNOME Shell extension geometry
	npm run test:extension

cov: ## Run test suite with branch coverage report
	$(PYTEST) --cov=accentor --cov-report=term-missing

check: lint lint-js typecheck cov test-js ## Run all quality checks (Python + JS)

dist: ## Build .deb engine package and extensions.gnome.org .zip archive into dist/
	$(PYTHON) scripts/build_packages.py

install: ## Install IBus engine and GNOME extension reversibly (requires sudo for IBus XML)
	$(PYTHON) scripts/install.py

install-extension: ## Install only the GNOME Shell extension into ~/.local (no sudo)
	$(PYTHON) scripts/install.py --extension-only

uninstall: ## Uninstall IBus engine and GNOME extension, restoring GNOME input-sources
	$(PYTHON) scripts/uninstall.py

clean: ## Remove build, test, and cache artifacts
	rm -rf build dist *.egg-info .pytest_cache .mypy_cache .ruff_cache .hypothesis .coverage htmlcov coverage.xml
