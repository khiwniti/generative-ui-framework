# Makefile for the Generative UI Framework (Python FastAPI server)
# ---------------------------------------------------------------
# This repository contains only the backend server (Python).
# The Makefile provides convenient shortcuts for common dev tasks.

# -----------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------
PYTHON      := python3
PIP         := $(PYTHON) -m pip
UVICORN     := uvicorn
# Adjust if your virtualenv is located elsewhere
VENV_DIR    := venv
ACTIVATE    := source $(VENV_DIR)/bin/activate
# ---------------------------------------------------------------

.PHONY: all install dev test lint format typecheck clean

# Default target – show help
all:
	@echo "Available targets:"
	@echo "  install      – install Python dependencies into the venv"
	@echo "  dev          – run the FastAPI server with auto-reload"
	@echo "  test         – run pytest (including property tests)"
	@echo "  lint         – lint code with ruff"
	@echo "  format       – auto‑format with black"
	@echo "  typecheck    – type‑check with mypy"
	@echo "  clean        – remove caches and temporary files"

# -----------------------------------------------------------------
# Dependency installation (creates venv if missing)
# -----------------------------------------------------------------
install:
	@if [ ! -d $(VENV_DIR) ]; then \
		$(PYTHON) -m venv $(VENV_DIR); \
	fi
	@$(ACTIVATE) && $(PIP) install --upgrade pip && \
		$(PIP) install -r requirements.txt

# -----------------------------------------------------------------
# Development server – auto‑reload on changes
# -----------------------------------------------------------------
dev:
	@$(ACTIVATE) && $(UVICORN) src.main:app --reload

# -----------------------------------------------------------------
# Testing (pytest – includes Hypothesis property tests)
# -----------------------------------------------------------------
test:
	@$(ACTIVATE) && pytest

# -----------------------------------------------------------------
# Linting with ruff (fast static analysis)
# -----------------------------------------------------------------
lint:
	@$(ACTIVATE) && ruff check src tests

# -----------------------------------------------------------------
# Code formatting with black (in‑place)
# -----------------------------------------------------------------
format:
	@$(ACTIVATE) && black src tests

# -----------------------------------------------------------------
# Type checking with mypy (strict mode)
# -----------------------------------------------------------------
typecheck:
	@$(ACTIVATE) && mypy src

# -----------------------------------------------------------------
# Clean up caches, .pyc files, pytest cache, coverage HTML, etc.
# -----------------------------------------------------------------
clean:
	@echo "Cleaning build artefacts…"
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@rm -rf .pytest_cache .mypy_cache .coverage htmlcov

# End of Makefile
