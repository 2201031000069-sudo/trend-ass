# Trading Copilot - AI-Powered Agentic Trading Assistant

An intelligent, multi-agent trading copilot that combines real-time market data, technical analysis, news sentiment, risk management, and portfolio tracking through a conversational AI interface. Built with LangGraph for agent orchestration, FastAPI for the backend, and Next.js for the frontend.

The system uses a supervisor-based multi-agent architecture where a routing supervisor delegates user queries to specialized agents (market data, technical analysis, news & sentiment, risk management, portfolio, memory, and alerts). Each agent can invoke tools and call external APIs (Upstox for Indian market data, OpenAI for LLM reasoning) to produce structured responses. A RAG (Retrieval-Augmented Generation) pipeline using pgvector enables semantic search over uploaded trading documents.

The frontend provides a real-time chat interface with server-sent events and WebSocket streaming, interactive dashboards for portfolio analytics, watchlist management, trade logging, and alert configuration. Docker Compose orchestrates the full stack including PostgreSQL with pgvector, Redis, Prometheus, and Grafana for monitoring.

## Architecture

```
┌────────────┐     ┌─────────────┐     ┌────────────┐
│  Next.js   │────▶│  FastAPI    │────▶│ PostgreSQL │
│  Frontend  │     │  Backend    │     │  + pgvector │
└────────────┘     └─────────────┘     └────────────┘
      │                  │                    │
      │                  │                    │
┌─────┴─────┐     ┌─────┴─────┐       ┌─────┴─────┐
│ WebSocket │     │   Redis   │       │   Redis   │
│ Streaming │     │  Cache    │       │  Session  │
└───────────┘     └───────────┘       └───────────┘
```

The backend uses LangGraph to build a **supervisor-based multi-agent graph**. User messages flow into a supervisor node that classifies the intent and routes to the appropriate specialist agent. Each agent returns its output to the supervisor, which decides whether to continue delegation or finish. Session state is persisted in Redis, conversation history is stored in PostgreSQL, and vector embeddings are stored using pgvector.

## Features

1. **Multi-Agent Chat** - Conversational interface powered by a LangGraph agent orchestration graph with supervisor routing to 7 specialist agents
2. **Real-Time Market Data** - Live stock quotes, OHLCV candles, option chains, and market depth via Upstox API integration
3. **Technical Analysis** - On-demand RSI, MACD, Bollinger Bands, Supertrend, and comprehensive multi-indicator analysis
4. **News & Sentiment** - Market summaries, symbol-specific news, and sentiment scoring for informed trading decisions
5. **Risk Management** - Position sizing calculators, risk/reward ratio analysis, and stop-loss recommendations
6. **Portfolio Tracking** - Multi-portfolio support with positions, P&L tracking, trade history, and analytics (Sharpe ratio, drawdown, win rate)
7. **Watchlists** - Create, manage, and monitor watchlists with default watchlist support
8. **Price Alerts** - Configurable price, indicator, and breakout alerts with automatic trigger evaluation
9. **RAG Document Search** - Upload trading documents (PDF, TXT, MD, CSV, JSON, HTML) with automatic chunking, embedding via OpenAI, and hybrid vector/keyword search
10. **Monitoring & Observability** - Prometheus metrics endpoint, structured logging with Loguru, Grafana dashboards, and health check endpoints

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, TypeScript, Tailwind CSS, Zustand, TanStack Query |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic |
| Agent Framework | LangGraph, LangChain, OpenAI GPT-4o |
| Database | PostgreSQL 16 + pgvector |
| Cache & Session | Redis 7 |
| Vector Embeddings | OpenAI text-embedding-3-small (1536-d) |
| Market Data | Upstox API |
| Auth | JWT (python-jose), bcrypt (passlib) |
| Streaming | Server-Sent Events (SSE), WebSockets |
| Monitoring | Prometheus, Grafana, Prometheus exporters |
| Containerization | Docker, Docker Compose |
| Testing | pytest, pytest-asyncio, pytest-cov |
| Logging | Loguru |
| Task Queue | Celery |

## Project Structure

```
tred-ass/
├── backend/
│   ├── app/
│   │   ├── agents/           # Multi-agent system (LangGraph)
│   │   │   ├── orchestrator.py   # AgentOrchestrator & graph construction
│   │   │   ├── supervisor.py     # Router/supervisor node
│   │   │   ├── state.py          # AgentState TypedDict
│   │   │   ├── tools.py          # LangChain tools (16 tools)
│   │   │   ├── market_agent.py
│   │   │   ├── technical_agent.py
│   │   │   ├── news_agent.py
│   │   │   ├── risk_agent.py
│   │   │   ├── portfolio_agent.py
│   │   │   ├── memory_agent.py
│   │   │   └── alert_agent.py
│   │   ├── api/v1/endpoints/  # REST API endpoints
│   │   │   ├── auth.py        # Signup, login, refresh, logout, me
│   │   │   ├── chat.py        # Chat sessions, messages, SSE stream, WebSocket
│   │   │   ├── market.py      # Quotes, candles, options, depth, indicators, search
│   │   │   ├── watchlist.py   # CRUD watchlists + items
│   │   │   ├── portfolio.py   # CRUD portfolios, positions, analytics
│   │   │   ├── trades.py      # CRUD trades, trade analytics
│   │   │   ├── alerts.py      # CRUD alerts, trigger check, toggle
│   │   │   ├── documents.py   # Upload, list, delete, search documents
│   │   │   └── health.py      # Health check endpoints
│   │   ├── core/              # Config, security, dependencies, logging, rate limit
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # Market, portfolio, alert, risk, technical, Upstox
│   │   ├── rag/               # Embedding, ingestion, retrieval, QA
│   │   ├── websocket/         # Connection manager, streaming
│   │   └── middleware/        # CORS, logging middleware
│   ├── alembic/               # Database migrations
│   ├── tests/                 # Test suite
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/               # Next.js pages (dashboard, chat, portfolio, trades, watchlists, settings)
│   │   ├── components/        # UI components (shadcn/ui)
│   │   ├── hooks/             # useAuth, useChat, useMarket, useWebSocket
│   │   ├── store/             # Zustand stores (auth, chat, market)
│   │   ├── lib/               # API client, auth helpers, utilities
│   │   └── types/             # TypeScript type definitions
│   ├── package.json
│   └── tailwind.config.ts
├── docker/
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   ├── nginx.conf
│   └── init-db.sql
├── monitoring/
│   ├── prometheus.yml
│   ├── docker-compose.monitoring.yml
│   └── grafana/
│       ├── datasources/
│       └── dashboards/
├── docker-compose.yml          # Development stack
├── docker-compose.prod.yml     # Production stack
├── .env.example
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose (optional but recommended)
- OpenAI API key
- Upstox API credentials (optional, for live market data)

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd tred-ass

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Frontend setup
cd ../frontend
npm install
```

### Configuration (.env)

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

Key configuration variables:

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | OpenAI API key for LLM agents |
| `DATABASE_URL` | PostgreSQL connection string with asyncpg |
| `REDIS_URL` | Redis connection string |
| `SECRET_KEY` | JWT signing secret (use `openssl rand -hex 32`) |
| `UPSTOX_API_KEY` | Upstox API key for market data |
| `CORS_ORIGINS` | JSON array of allowed origins |

### Running with Docker

```bash
# Start full stack
docker compose up -d

# Start with monitoring stack
docker compose -f docker-compose.yml -f monitoring/docker-compose.monitoring.yml up -d

# Access
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
# Grafana: http://localhost:3001 (admin:admin)
# Prometheus: http://localhost:9090
```

### Running without Docker

```bash
# Start PostgreSQL (must have pgvector extension)
# Start Redis

# Backend
cd backend
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm run dev
```

## API Documentation

When running in debug mode (`DEBUG=true` in `.env`), interactive API documentation is available at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### API Base URL

All API endpoints are prefixed with `/api/v1`.

### Authentication

Most endpoints require a Bearer JWT token obtained via `/api/v1/auth/login` or `/api/v1/auth/signup`.

```
Authorization: Bearer <access_token>
```

## Multi-Agent System

The system uses a **supervisor-based multi-agent architecture** built with LangGraph. See [docs/AGENTS.md](docs/AGENTS.md) for complete documentation.

| Agent | Responsibility |
|-------|---------------|
| **Supervisor** | Routes queries to the correct specialist agent based on intent classification |
| **Market Agent** | Fetches real-time quotes, candles, option chains, market depth |
| **Technical Agent** | Computes RSI, MACD, Bollinger Bands, Supertrend, comprehensive analysis |
| **News Agent** | Retrieves news headlines and market summaries, analyzes sentiment |
| **Risk Agent** | Calculates position sizing, risk/reward ratios, stop-loss levels |
| **Portfolio Agent** | Analyzes portfolio health, P&L, trade history, rebalancing suggestions |
| **Memory Agent** | Stores/retrieves user preferences, trading style, past context in Redis |
| **Alert Agent** | Evaluates price conditions, checks triggered alerts, generates notifications |

### Agent Flow

```
User Query → Supervisor → [Market | Technical | News | Risk | Portfolio | Memory | Alert] → Supervisor → FINISH
```

After each agent execution, control returns to the supervisor which decides whether to invoke another agent or finish.

## RAG System

Upload trading documents and ask questions about them. See [docs/RAG.md](docs/RAG.md) for complete documentation.

- **Embeddings**: OpenAI `text-embedding-3-small` (1536 dimensions)
- **Chunking**: RecursiveCharacterTextSplitter (1000 chars, 200 overlap)
- **Storage**: pgvector (cosine distance) in PostgreSQL
- **Retrieval**: Vector similarity + hybrid (vector 70% + keyword 30%)
- **Answering**: GPT-4o-mini with source citation

## Testing

```bash
cd backend
pytest                          # Run all tests
pytest --cov=app                # With coverage
pytest tests/test_agents.py     # Agent system tests
pytest tests/test_rag.py        # RAG system tests
pytest tests/test_risk_manager.py
pytest tests/test_schemas.py
pytest tests/test_websocket.py
```

## Monitoring

The monitoring stack (optional) provides:

- **Prometheus** - Metrics collection at `/metrics` endpoint
- **Grafana** - Pre-configured dashboards for API performance, agent latency, database, and Redis
- **Postgres Exporter** - Database query performance and connection pool metrics
- **Redis Exporter** - Cache hit rates and memory usage

Start with: `docker compose -f docker-compose.yml -f monitoring/docker-compose.monitoring.yml up -d`

## Deployment

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for complete deployment guide covering Docker Compose production stack, SSL/TLS setup with Nginx, scaling, backup, and troubleshooting.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

Please ensure tests pass and coverage is maintained.

## License

MIT
