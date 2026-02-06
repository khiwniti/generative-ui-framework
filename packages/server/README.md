# Generative UI Framework - Server

Backend services for the Generative UI Framework, built with FastAPI and Python.

## Features

- FastAPI with WebSocket support
- Redis for state management and pub/sub
- Component registry and validation
- AI framework adapters (LangChain, CrewAI, AutoGen)
- Property-based testing with Hypothesis

## Installation

### Using pip with pyproject.toml (recommended)

```bash
# Install with development dependencies
pip install -e ".[dev]"

# Install with specific AI framework
pip install -e ".[langchain]"
pip install -e ".[crewai]"
pip install -e ".[autogen]"

# Install with all AI frameworks
pip install -e ".[all]"
```

### Using requirements.txt

```bash
# Production dependencies
pip install -r requirements.txt

# Development dependencies
pip install -r requirements-dev.txt
```

## Development

### Start the server

```bash
python -m uvicorn src.main:app --reload
```

The API will be available at `http://localhost:8000`

### Run tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_main.py

# Run with verbose output
pytest -v
```

### Linting and formatting

```bash
# Check code style
ruff check src tests
black --check src tests
mypy src

# Auto-fix and format
ruff check --fix src tests
black src tests
```

## Project Structure

```
packages/server/
├── src/
│   ├── __init__.py
│   ├── main.py           # FastAPI application
│   ├── api/              # API routes
│   ├── core/             # Core services
│   ├── models/           # Pydantic models
│   ├── utils/            # Utilities
│   ├── registry/         # Component registry
│   └── adapters/         # AI framework adapters
├── tests/
│   ├── __init__.py
│   └── test_main.py
├── pyproject.toml        # Project configuration
├── requirements.txt      # Production dependencies
└── README.md            # This file
```

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Configuration

Configuration is managed through environment variables. Create a `.env` file:

```env
# Server
HOST=0.0.0.0
PORT=8000
DEBUG=true

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Security
API_KEY=your-api-key-here
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000
```

## Testing

The server uses pytest with Hypothesis for property-based testing:

```python
from hypothesis import given, strategies as st

@given(st.text(), st.integers())
def test_state_management(key, value):
    """Property test for state management"""
    state_manager.set(key, value)
    assert state_manager.get(key) == value
```

## License

MIT
