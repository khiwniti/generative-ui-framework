# Makefile for the Generative UI Framework (Python FastAPI server)
# ---------------------------------------------------------------
# This repository contains only the backend server (Python).
# The Makefile provides shortcuts for common dev tasks:
#   - install   : set up a virtual‑env and install deps
#   - dev       : run the FastAPI server with auto‑reload
#   - test      : run pytest (including property tests)
#   - lint      : static analysis with ruff
#   - format    : code formatting with black
#   - typecheck : type‑checking with mypy
#   - clean     : remove caches and temporary files
# Extend as needed for a client or other tools.

# -----------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------
PYTHON   := python3
PIP      := $(PYTHON) -m pip
UVICORN  := uvicorn
SERVER_DIR := packages/server
VENV     := $(SERVER_DIR)/.venv
ACTIVATE := source $(VENV)/bin/activate

# -----------------------------------------------------------------
# Default target – show help
# -----------------------------------------------------------------
.PHONY: all
all:
	@echo "Available targets:"
	@echo "  install   – create .venv and install Python deps"
	@echo "  dev       – run the FastAPI server (auto‑reload)"
	@echo "  test      – run pytest (including Hypothesis tests)"
	@echo "  lint      – static analysis with ruff"
	@echo "  format    – code formatting with black"
	@echo "  typecheck – type‑checking with mypy"
	@echo "  clean     – clean caches and temporary files"

# -----------------------------------------------------------------
# Dependency installation (creates .venv if missing)
# -----------------------------------------------------------------
.PHONY: install
install:
	@if [ ! -d $(VENV) ]; then \
		$(PYTHON) -m venv $(VENV); \
	fi
	@$(ACTIVATE) && $(PIP) install --upgrade pip && \
		cd $(SERVER_DIR) && $(PIP) install -r requirements.txt

# -----------------------------------------------------------------
# Development server – auto‑reload on changes
# -----------------------------------------------------------------
.PHONY: dev
dev:
	@$(ACTIVATE) && cd $(SERVER_DIR) && $(UVICORN) src.main:app --reload

# -----------------------------------------------------------------
# Testing (pytest – includes property tests)
# -----------------------------------------------------------------
.PHONY: test
test:
	@$(ACTIVATE) && cd $(SERVER_DIR) && pytest

# -----------------------------------------------------------------
# Linting with ruff
# -----------------------------------------------------------------
.PHONY: lint
lint:
	@$(ACTIVATE) && cd $(SERVER_DIR) && ruff check src tests

# -----------------------------------------------------------------
# Formatting with black
# -----------------------------------------------------------------
.PHONY: format
format:
	@$(ACTIVATE) && cd $(SERVER_DIR) && black src tests

# -----------------------------------------------------------------
# Type checking with mypy (strict mode)
# -----------------------------------------------------------------
.PHONY: typecheck
typecheck:
	@$(ACTIVATE) && cd $(SERVER_DIR) && mypy src

# -----------------------------------------------------------------
# Clean up artefacts
# -----------------------------------------------------------------
.PHONY: clean
clean:
	@echo "Cleaning caches and temporary files…"
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@rm -rf .pytest_cache .mypy_cache .coverage htmlcov $(VENV)
