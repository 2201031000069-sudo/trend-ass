# Architecture Overview

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                                │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                    Next.js Frontend                          │  │
│  │  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐   │  │
│  │  │ Dashboard│ │ Chat UI │ │Portfolio │ │ Settings       │   │  │
│  │  └─────────┘ └──────────┘ └──────────┘ └───────────────┘   │  │
│  │  ┌──────────────────────────────────────────────────────┐   │  │
│  │  │  Zustand Stores │ TanStack Query │ WebSocket Hooks  │   │  │
│  │  └──────────────────────────────────────────────────────┘   │  │
│  └──────────────────────────────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────────────────────────┘
                       │ HTTP REST / WebSocket / SSE
                       ▼
┌──────────────────────────────────────────────────────────────────────┐
│                     API GATEWAY (Nginx)                              │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │  Rate Limiting │ SSL Termination │ Reverse Proxy │ Caching  │   │
│  └──────────────────────────────────────────────────────────────┘   │
└──────────────────────┬──────────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER (FastAPI)                       │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                   REST API Endpoints                          │   │
│  │  /api/v1/auth │ /api/v1/chat │ /api/v1/market                │   │
│  │  /api/v1/watchlist │ /api/v1/portfolio │ /api/v1/trades      │   │
│  │  /api/v1/alerts │ /api/v1/documents │ /api/v1/health         │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │              Multi-Agent System (LangGraph)                   │   │
│  │  ┌──────────┐                                                │   │
│  │  │Supervisor│◄───────────┐                                   │   │
│  │  └─────┬────┘            │                                   │   │
│  │        │                 │                                   │   │
│  │  ┌─────┴──────────┬──────┴──────────┬──────────────┐        │   │
│  │  ▼                ▼                 ▼              ▼        │   │
│  │ ┌────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐   │   │
│  │ │Market  │ │Technical   │ │News &      │ │Risk        │   │   │
│  │ │Agent   │ │Agent       │ │Sentiment   │ │Agent       │   │   │
│  │ └────────┘ └────────────┘ └────────────┘ └────────────┘   │   │
│  │ ┌────────┐ ┌────────────┐ ┌────────────┐                 │   │
│  │ │Portfolio│ │Memory      │ │Alert       │                 │   │
│  │ │Agent   │ │Agent       │ │Agent       │                 │   │
│  │ └────────┘ └────────────┘ └────────────┘                 │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │              RAG Pipeline                                    │   │
│  │  Document Ingestion → Chunking → Embedding → pgvector        │   │
│  │  Query → Embedding → Hybrid Search → LLM Answer              │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │              WebSocket Manager                                │   │
│  │  Chat Streaming │ Market Data Streams │ Alert Streams        │   │
│  └──────────────────────────────────────────────────────────────┘   │
└──────────┬──────────────────────────┬───────────────────────────────┘
           │                          │
           ▼                          ▼
┌─────────────────────┐   ┌─────────────────────┐
│   PostgreSQL 16     │   │     Redis 7         │
│   + pgvector        │   │                     │
│                     │   │ • Session Store     │
│  • User data        │   │ • Agent State Cache │
│  • Chat history     │   │ • Rate Limiting     │
│  • Portfolios       │   │ • Market Data Cache │
│  • Trades           │   │ • User Preferences  │
│  • Watchlists       │   │ • Memory Storage    │
│  • Alerts           │   │                     │
│  • Documents        │   └─────────────────────┘
│  • Vector embeddings│
└─────────────────────┘
```

## Multi-Agent Architecture

The agent system is built on **LangGraph's StateGraph** with a supervisor-based routing pattern. Each node in the graph is a Python function that receives and returns `AgentState`.

### Graph Structure

```
                    ┌──────────────────┐
                    │   ENTRY POINT    │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │   SUPERVISOR     │  ◄──────────────┐
                    │  (Router/LLM)   │                  │
                    └────┬──────┬─────┘                  │
                         │      │                        │
           ┌─────────────┼──────┼──────────┐             │
           ▼             ▼      ▼          ▼             │
    ┌──────────┐ ┌──────────┐ ┌────────┐ ┌────────┐     │
    │  Market  │ │Technical │ │  News  │ │  Risk  │     │
    │  Agent   │ │  Agent   │ │ Agent  │ │ Agent  │     │
    └────┬─────┘ └────┬─────┘ └────┬───┘ └────┬───┘     │
         │            │            │          │          │
         └────────────┼────────────┼──────────┘          │
                      │            │                     │
              ┌───────┴────┐ ┌─────┴──────┐             │
              │ Portfolio  │ │  Memory    │             │
              │   Agent    │ │  Agent     │             │
              └───────┬────┘ └─────┬──────┘             │
                      │            │                     │
                      └────────────┼─────────────────────┘
                                   │
                                   ▼
                           ┌──────────────┐
                           │    FINISH    │
                           │    (END)     │
                           └──────────────┘
```

Every agent node returns control to the supervisor after execution. The supervisor examines accumulated agent outputs and decides whether to:

1. Route to another agent for additional analysis
2. Finish and compile the final response

### State Machine

The `AgentState` TypedDict carries the following keys through the graph:

```python
class AgentState(TypedDict):
    messages: list[dict]              # Conversation history
    current_agent: str | None         # Currently selected agent
    session_id: str                   # Chat session identifier
    user_id: str                      # User identifier
    context: dict                     # Session context
    agent_outputs: dict               # Accumulated outputs from all agents
    final_response: str | None        # Final compiled response
    iteration_count: int              # Prevents infinite loops

    # Technical analysis fields
    technical_summary: str | None
    key_levels: list[float] | None
    trend_direction: str | None
    indicators: dict | None

    # News fields
    news_summary: str | None
    sentiment_score: float | None
    key_events: list[str] | None

    # Risk fields
    risk_assessment: str | None
    suggested_position_size: int | None
    stop_loss: float | None
    risk_reward_ratio: float | None

    # Portfolio fields
    portfolio_summary: dict | None
    performance: dict | None
    recommendations: list[str] | None

    # Memory fields
    context_memories: list[dict] | None
    user_preferences: dict | None

    # Alert fields
    triggered_alerts: list[dict] | None
    alert_recommendations: list[str] | None
```

### Supervisor Decision Schema

```python
class SupervisorDecision(BaseModel):
    next_agent: Literal[
        "market_agent",
        "technical_analysis_agent",
        "news_agent",
        "risk_agent",
        "portfolio_agent",
        "memory_agent",
        "alert_agent",
        "FINISH",
    ]
    reasoning: str  # LLM-generated reasoning for the routing decision
```

## Data Flow

### Chat Message Flow (REST)

```
User → POST /api/v1/chat/send
  → Authenticate (JWT)
  → Save user message to ChatHistory in PostgreSQL
  → Invoke AgentOrchestrator.process()
    → Build initial AgentState
    → Execute LangGraph (Supervisor → Agent(s) → Supervisor → FINISH)
    → Compile final response from agent_outputs
  → Save assistant response to ChatHistory
  → Return ChatResponse
```

### Chat Message Flow (SSE Stream)

```
User → POST /api/v1/chat/stream
  → Authenticate (JWT)
  → Save user message to ChatHistory
  → Invoke AgentOrchestrator.process_stream()
    → Stream ASTREAM_EVENTS from LangGraph
    → Yield "AGENT:<name>" events for agent transitions
    → Yield "TOKEN:<content>" for LLM token streaming
    → Yield "DONE:<response>" on completion
  → Save assistant message to ChatHistory
```

### Chat Message Flow (WebSocket)

```
User → ws://host/api/v1/chat/ws/{session_id}
  → Accept WebSocket
  → Receive auth token as first JSON message
  → Send {"event": "connected"}
  → Loop: receive messages → invoke orchestrator → stream chunks → send "done"
```

### Market Data Flow

```
User → GET /api/v1/market/quote/{symbol}
  → MarketService.get_quote(symbol, exchange)
    → Check Redis cache (TTL-based)
    → If miss: call Upstox API
    → Cache result in Redis
    → Return QuoteResponse
```

### RAG Query Flow

```
User → POST /api/v1/documents/upload
  → Validate file type (.txt, .md, .pdf, .csv, .json, .html)
  → Read content, create Document record
  → Chunk text (RecursiveCharacterTextSplitter, 500 words, 50 overlap)
  → Create DocumentChunk records
  → Compute embeddings via OpenAI API
  → Store embeddings in pgvector column

User → POST /api/v1/documents/search
  → Embed query text
  → Vector similarity search (cosine distance) via pgvector
  → Score and rank results
  → Return top-k chunks
```

## Component Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                     FastAPI Application                          │
│                                                                  │
│  ┌─────────────┐  ┌──────────────────┐  ┌──────────────────┐   │
│  │ Middleware   │  │ API Routers      │  │ WebSocket        │   │
│  │ • CORS       │  │ • /auth          │  │ Manager          │   │
│  │ • Logging    │  │ • /chat          │  │ • Chat stream    │   │
│  │ • Rate Limit │  │ • /market        │  │ • Market data    │   │
│  └─────────────┘  │ • /watchlist     │  │ • Alerts         │   │
│                    │ • /portfolio     │  │ • Portfolio      │   │
│  ┌─────────────┐  │ • /trades        │  └──────────────────┘   │
│  │ Dependencies│  │ • /alerts        │                          │
│  │ • get_db    │  │ • /documents     │  ┌──────────────────┐   │
│  │ • get_redis │  │ • /health        │  │ Agent            │   │
│  │ • get_auth  │  └──────────────────┘  │ Orchestrator     │   │
│  └─────────────┘                        │ • market_graph   │   │
│                                          │ • chat_graph     │   │
│  ┌─────────────┐  ┌──────────────────┐  │ • process()      │   │
│  │ Services    │  │ RAG Pipeline     │  │ • process_stream()│   │
│  │ • Market    │  │ • Embedding      │  └──────────────────┘   │
│  │ • Technical │  │ • Ingestion      │                          │
│  │ • Risk      │  │ • Retrieval      │  ┌──────────────────┐   │
│  │ • Portfolio │  │ • QA             │  │ Celery Tasks     │   │
│  │ • Alert     │  └──────────────────┘  │ • Alert checking │   │
│  │ • Upstox    │                        │ • Data refresh   │   │
│  └─────────────┘                        └──────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
```

## Deployment Architecture

### Development

```
┌─────────────────────────────────────────────────┐
│  docker-compose.yml                              │
│                                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │PostgreSQL│  │  Redis   │  │  Nginx   │       │
│  │ :5432    │  │ :6379    │  │ (prod)   │       │
│  └──────────┘  └──────────┘  └──────────┘       │
│  ┌──────────┐  ┌──────────┐                      │
│  │ Backend  │  │ Frontend │                      │
│  │ :8000    │  │ :3000    │                      │
│  └──────────┘  └──────────┘                      │
└─────────────────────────────────────────────────┘
```

### Production

```
┌─────────────────────────────────────────────────┐
│  docker-compose.prod.yml                         │
│                                                   │
│  ┌──────────┐  ┌──────────┐  ┌────────────────┐ │
│  │PostgreSQL│  │  Redis   │  │  Nginx (SSL)   │ │
│  │ :5432    │  │ :6379    │  │ :80 → :443     │ │
│  └──────────┘  └──────────┘  └────────────────┘ │
│  ┌──────────────┐  ┌──────────┐                  │
│  │ Backend x 2  │  │ Frontend │                  │
│  │ :8000 (scale)│  │ :3000    │                  │
│  └──────────────┘  └──────────┘                  │
└─────────────────────────────────────────────────┘
```

### Monitoring Stack

```
┌─────────────────────────────────────────────────┐
│  docker-compose.monitoring.yml                    │
│                                                   │
│  ┌──────────┐  ┌──────────┐  ┌────────────┐     │
│  │Prometheus│  │ Postgres │  │  Redis     │     │
│  │ :9090    │  │ Exporter │  │  Exporter  │     │
│  └──────────┘  │ :9187    │  │  :9121     │     │
│                └──────────┘  └────────────┘     │
│  ┌──────────┐  ┌──────────┐                      │
│  │ Grafana  │  │   Node   │                      │
│  │ :3001    │  │ Exporter │                      │
│  └──────────┘  │ :9100    │                      │
│                └──────────┘                      │
└─────────────────────────────────────────────────┘
```
