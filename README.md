# Generative UI Framework

An open-source AI-powered framework enabling AI agents to dynamically generate, edit, and control UI components in real-time.

## 🚀 Overview

The Generative UI Framework provides a complete solution for integrating AI capabilities into web applications with support for multiple AI agent frameworks (LangChain, CrewAI, AutoGen), real-time state synchronization, and a fully customizable design system.

### Key Features

- 🎨 **Dynamic Component Generation**: AI agents generate UI components from natural language
- 🔄 **Real-Time Synchronization**: State changes propagate instantly across all clients (<100ms)
- 🤖 **Multi-Framework Support**: Works with LangChain, CrewAI, AutoGen, and custom adapters
- 🎭 **Customizable Design System**: Theme system with component, page, and global token overrides
- 🔐 **Security First**: XSS prevention, code injection blocking, rate limiting, and auth hooks
- ⚡ **High Performance**: 60fps rendering, lazy loading, virtualization for large component trees
- 🧪 **Property-Based Testing**: 60+ correctness properties validated with 100+ iterations each

## 📋 Prerequisites

- **Node.js**: 18.0.0 or higher
- **npm**: 9.0.0 or higher
- **Python**: 3.11 or higher
- **pip**: Latest version
- **Docker**: For Redis (optional but recommended)

## 🏗️ Project Structure

```
generative-ui-framework/
├── packages/
│   ├── client/                 # TypeScript/React SDK
│   │   ├── src/
│   │   │   ├── components/    # React components
│   │   │   ├── hooks/         # React hooks
│   │   │   ├── types/         # TypeScript types
│   │   │   ├── utils/         # Utilities
│   │   │   ├── state/         # State management
│   │   │   ├── registry/      # Component registry client
│   │   │   └── test/          # Test utilities
│   │   ├── tests/             # Test files
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   ├── vite.config.ts
│   │   └── .eslintrc.cjs
│   │
│   └── server/                # Python/FastAPI backend
│       ├── src/
│       │   ├── api/           # FastAPI routes
│       │   ├── core/          # Core services
│       │   ├── models/        # Pydantic models
│       │   ├── utils/         # Utilities
│       │   ├── registry/      # Component registry
│       │   ├── adapters/      # AI framework adapters
│       │   └── main.py        # Application entry point
│       ├── tests/             # Test files
│       └── pyproject.toml
│
├── .kiro/                     # Kiro specifications
│   └── specs/
│       └── generative-ui-framework/
│           ├── requirements.md
│           ├── design.md
│           └── tasks.md
│
├── package.json               # Root workspace configuration
├── docker-compose.yml         # Redis configuration
└── README.md                  # This file
```

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd generative-ui-framework
```

### 2. Install Dependencies

#### Install Root Dependencies
```bash
npm install
```

#### Install Client Dependencies
```bash
cd packages/client
npm install
cd ../..
```

#### Install Server Dependencies
```bash
cd packages/server
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e ".[dev]"
cd ../..
```

### 3. Start Redis (Optional)

If you have Docker installed:

```bash
docker-compose up -d
```

Or install and run Redis locally following the [Redis installation guide](https://redis.io/docs/getting-started/installation/).

### 4. Run Development Servers

#### Start Backend Server
```bash
npm run server:dev
# Or manually:
# cd packages/server
# python -m uvicorn src.main:app --reload
```

The API will be available at `http://localhost:8000`

#### Start Frontend Development Server
```bash
npm run client:dev
# Or manually:
# cd packages/client
# npm run dev
```

The development server will be available at `http://localhost:5173`

## 🧪 Testing

### Run All Tests

```bash
npm test
```

### Run Client Tests

```bash
npm run client:test
# Or with coverage:
cd packages/client
npm run test:coverage
```

### Run Server Tests

```bash
npm run server:test
# Or with coverage:
cd packages/server
pytest --cov=src --cov-report=html
```

### Property-Based Tests

The framework includes 60+ property-based tests using:
- **Frontend**: fast-check (TypeScript)
- **Backend**: Hypothesis (Python)

Each property test runs 100+ iterations with randomized inputs to verify correctness properties.

## 🔧 Development Commands

### Workspace Commands (from root)

```bash
# Development
npm run dev              # Start all dev servers
npm run build            # Build all packages
npm run test             # Run all tests
npm run lint             # Lint all packages
npm run format           # Format all code
npm run typecheck        # Type check TypeScript
npm run clean            # Clean all build artifacts

# Client-specific
npm run client:dev       # Start client dev server
npm run client:build     # Build client package
npm run client:test      # Run client tests

# Server-specific
npm run server:dev       # Start server with hot reload
npm run server:test      # Run server tests
npm run server:lint      # Lint Python code
npm run server:format    # Format Python code
```

### Client Commands (from packages/client)

```bash
npm run dev              # Start Vite dev server
npm run build            # Build for production
npm run test             # Run tests in watch mode
npm run test:ui          # Run tests with UI
npm run test:coverage    # Run tests with coverage
npm run lint             # Lint TypeScript code
npm run lint:fix         # Lint and auto-fix
npm run format           # Format with Prettier
npm run typecheck        # Type check without emit
```

### Server Commands (from packages/server)

```bash
# Development
python -m uvicorn src.main:app --reload

# Testing
pytest                                    # Run all tests
pytest --cov=src                         # With coverage
pytest --cov=src --cov-report=html       # HTML coverage report
pytest -v                                # Verbose output
pytest tests/test_main.py                # Run specific test file

# Linting and Formatting
ruff check src tests                     # Lint with ruff
ruff check --fix src tests               # Auto-fix issues
black src tests                          # Format with black
black --check src tests                  # Check formatting
mypy src                                 # Type check with mypy
```

## 🏛️ Architecture

### Three-Layer Architecture

1. **Frontend SDK** (`packages/client`)
   - React components and hooks
   - WebSocket client with auto-reconnection
   - State management client
   - Type-safe TypeScript API

2. **Backend Services** (`packages/server`)
   - FastAPI with WebSocket support
   - Redis for state persistence and pub/sub
   - Component registry and validation
   - AI framework adapters

3. **AI Integration Layer**
   - Framework-agnostic adapter interface
   - LangChain, CrewAI, AutoGen adapters
   - Multi-agent orchestration
   - UI actions as tools/functions

### Tech Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Frontend Runtime | TypeScript | 5.3+ |
| Frontend Framework | React | 18.2+ |
| Frontend Build | Vite | 5.0+ |
| Frontend Testing | Vitest + fast-check | Latest |
| Backend Runtime | Python | 3.11+ |
| Backend Framework | FastAPI | 0.109+ |
| Backend Testing | pytest + Hypothesis | Latest |
| State Store | Redis | 7+ |
| Real-Time | WebSocket | RFC 6455 |

## 📚 Documentation

- [Requirements Document](.kiro/specs/generative-ui-framework/requirements.md) - Detailed requirements and acceptance criteria
- [Design Document](.kiro/specs/generative-ui-framework/design.md) - Architecture and design decisions
- [Implementation Tasks](.kiro/specs/generative-ui-framework/tasks.md) - Development roadmap and tasks

## 🔐 Security

- ✅ XSS prevention with HTML sanitization
- ✅ Code injection blocking
- ✅ Input validation and sanitization
- 🔄 Rate limiting (in progress)
- 🔄 Authentication/authorization hooks (in progress)
- 🔄 Route allowlist validation (in progress)

## ⚡ Performance Goals

- **<100ms** update latency for state synchronization
- **60fps** rendering (16ms frame budget)
- **1000+** concurrent component updates
- Support component trees up to **1000 nodes** before virtualization

## 🤝 Contributing

We welcome contributions! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`npm test`)
5. Run linting (`npm run lint`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

### Code Style

- **TypeScript**: Follow ESLint configuration, use Prettier for formatting
- **Python**: Follow PEP 8, use Black for formatting, use type hints
- **Tests**: Write both unit tests and property-based tests
- **Commits**: Use conventional commit messages

## 📝 License

MIT License - see [LICENSE](./LICENSE) for details.

## 🙏 Acknowledgments

Built with:
- [React](https://react.dev/) - UI library
- [FastAPI](https://fastapi.tiangolo.com/) - Backend framework
- [Vite](https://vitejs.dev/) - Build tool
- [Vitest](https://vitest.dev/) - Testing framework
- [fast-check](https://fast-check.dev/) - Property-based testing
- [Hypothesis](https://hypothesis.readthedocs.io/) - Property-based testing
- [Redis](https://redis.io/) - State store

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/org/generative-ui-framework/issues)
- **Discussions**: [GitHub Discussions](https://github.com/org/generative-ui-framework/discussions)

---

**Built with ❤️ for the AI-powered future of UI development**
