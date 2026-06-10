# Multi-Agent System

## Architecture Overview

The multi-agent system is built on **LangGraph's StateGraph** with a **supervisor-based orchestration** pattern. A central supervisor LLM routes user queries to specialist agents, each of which has access to domain-specific tools. After each agent execution, control returns to the supervisor for further routing or finalization.

### Graph Structure

```
                         ┌──────────────┐
                         │   SUPERVISOR │ ◄───────────────────────┐
                         │  (GPT-4o)    │                         │
                         └──────┬───────┘                         │
                                │                                 │
              ┌─────────────────┼─────────────────┐               │
              ▼                 ▼                  ▼               │
     ┌────────────────┐ ┌────────────────┐ ┌──────────────┐       │
     │  MARKET AGENT  │ │  TECHNICAL     │ │  NEWS AGENT  │       │
     │  (quotes,      │ │  ANALYSIS      │ │  (news,      │       │
     │   candles,     │ │  AGENT         │ │   sentiment, │       │
     │   options,     │ │  (RSI, MACD,   │ │   market     │       │
     │   depth,       │ │   BB,          │ │   summary)   │       │
     │   search)      │ │   Supertrend)  │ │              │       │
     └────────────────┘ └────────────────┘ └──────────────┘       │
              │                 │                  │               │
              └─────────────────┼──────────────────┘               │
                                │                                  │
     ┌────────────────┐ ┌───────┴────────┐ ┌──────────────┐       │
     │  RISK AGENT    │ │  PORTFOLIO     │ │  MEMORY      │       │
     │  (position     │ │  AGENT         │ │  AGENT       │       │
     │   sizing,      │ │  (portfolio,   │ │  (preferences,│       │
     │   risk/reward, │ │   positions,   │ │   context,    │       │
     │   stop loss)   │ │   trades)      │ │   memories)  │       │
     └────────────────┘ └────────────────┘ └──────────────┘       │
              │                 │                  │               │
              └─────────────────┼──────────────────┘               │
                                │                                  │
                       ┌────────┴────────┐                        │
                       │  ALERT AGENT    │                        │
                       │  (price alerts,  │                        │
                       │   indicator      │                        │
                       │   alerts,        │                        │
                       │   triggers)      │                        │
                       └─────────────────┘                        │
                                │                                  │
                                ▼                                  │
                       ┌──────────────┐                            │
                       │    FINISH    ├────────────────────────────┘
                       │    (END)     │
                       └──────────────┘
```

### Key Design Points

- **Supervisor routing:** The supervisor receives the full agent state (including previous agent outputs) and decides the next step. It uses a structured output (`SupervisorDecision`) to guarantee a valid agent name.
- **Cyclic graph:** After every agent node, control returns to the supervisor. This allows multi-step reasoning (e.g., market data → technical analysis → risk assessment).
- **Recursion limit:** The graph has a recursion limit of 25 to prevent infinite loops.
- **State persistence:** Agent state is persisted to Redis (session key: `agent:session:{user_id}:{session_id}`) with a 1-hour TTL.

---

## Agent Descriptions

### Supervisor

**File:** `backend/app/agents/supervisor.py`

**Purpose:** Routes user queries to the appropriate specialist agent based on intent classification.

**Capabilities:**
- Analyzes conversation history and current query
- Reads context from memory (user preferences, past queries)
- Reviews outputs from previously executed agents
- Selects the single best next agent or FINISH

**LLM Configuration:**
- Model: `gpt-4o` (configurable via `OPENAI_MODEL`)
- Temperature: 0
- Structured output: `SupervisorDecision` (Pydantic model)

**System Prompt:** Detailed description of all 7 agents with specific routing criteria.

**State Transitions:**
```
SUPERVISOR → {market_agent | technical_analysis_agent | news_agent |
              risk_agent | portfolio_agent | memory_agent | alert_agent | FINISH}
```

### Market Agent

**File:** `backend/app/agents/market_agent.py`

**Purpose:** Fetches real-time and historical market data.

**Capabilities:**
- Current stock quotes (price, change, volume, bid/ask)
- Historical OHLCV candles (multiple intervals: 1m to 1w)
- Option chain data (calls/puts by strike and expiry)
- Market depth / order book (bid/ask levels)
- Symbol search by company name or ticker

**Tools:**
| Tool | Description |
|------|-------------|
| `get_stock_quote(symbol)` | Current price, change, volume |
| `get_historical_candles(symbol, interval, from, to)` | OHLCV candle data |
| `get_option_chain(symbol, expiry)` | Option chain with OI and volume |
| `get_market_depth(symbol)` | Order book bid/ask levels |
| `search_symbols(query)` | Search symbols by name/query |

**Inputs:** User query with symbol mention (e.g., "What's RELIANCE trading at?")
**Outputs:** Structured market data response + tool execution results
**State Updates:** Updates `agent_outputs["market_agent"]`

### Technical Analysis Agent

**File:** `backend/app/agents/technical_agent.py`

**Purpose:** Computes technical indicators and generates trading insights.

**Capabilities:**
- RSI (Relative Strength Index) with overbought/oversold signals
- MACD (Moving Average Convergence Divergence) with signal direction
- Bollinger Bands (20-period, 2σ) with price position analysis
- Supertrend indicator with trend direction
- Comprehensive multi-indicator analysis with bullish/bearish signal count

**Tools:**
| Tool | Description |
|------|-------------|
| `calculate_rsi(symbol, period)` | RSI value + signal (overbought/oversold/neutral) |
| `calculate_macd(symbol)` | MACD line, signal line, histogram, direction |
| `calculate_bollinger_bands(symbol)` | Upper, middle, lower bands + bandwidth |
| `calculate_supertrend(symbol)` | Supertrend value, direction, support/resistance |
| `get_technical_analysis(symbol)` | Comprehensive multi-indicator analysis |

**Inputs:** User query requesting technical analysis (e.g., "Analyze HDFC Bank technically")
**Outputs:** Technical summary, trend direction, key levels, indicator values
**State Updates:**
- `technical_summary` — Human-readable analysis text
- `trend_direction` — `"bullish"`, `"bearish"`, or `"neutral"`
- `key_levels` — Support/resistance price levels
- `indicators` — Raw indicator values dictionary

### News & Sentiment Agent

**File:** `backend/app/agents/news_agent.py`

**Purpose:** Fetches market news and analyzes sentiment.

**Capabilities:**
- Symbol-specific news headlines
- Overall market conditions summary
- Sentiment analysis (bullish/bearish factors)

**Tools:**
| Tool | Description |
|------|-------------|
| `get_news(symbol)` | Latest news headlines for a symbol |
| `get_market_summary()` | Overall market conditions and key themes |

**Inputs:** User query about news or market outlook (e.g., "Any news on TCS?")
**Outputs:** News summary with sentiment assessment
**State Updates:**
- `news_summary` — Human-readable news analysis
- `sentiment_score` — Float (0.0-1.0), currently default 0.5
- `key_events` — List of key event strings

### Risk Management Agent

**File:** `backend/app/agents/risk_agent.py`

**Purpose:** Assesses trade risk and recommends position sizing.

**Capabilities:**
- Optimal position size calculation based on account capital and risk percentage
- Risk/reward ratio calculation
- Stop-loss level recommendations
- Overall risk rating (low/medium/high)

**Tools:**
| Tool | Description |
|------|-------------|
| `calculate_position_size(capital, risk_pct, entry, stop)` | Optimal shares/contracts |
| `calculate_risk_reward(entry, target, stop)` | R/R ratio |

**Inputs:** Trade details (capital, entry, stop loss, target)
**Outputs:** Risk assessment, position size, stop loss, risk/reward ratio
**State Updates:**
- `risk_assessment` — Human-readable risk analysis
- `suggested_position_size` — Integer number of shares
- `stop_loss` — Float stop loss price
- `risk_reward_ratio` — Float ratio

### Portfolio Agent

**File:** `backend/app/agents/portfolio_agent.py`

**Purpose:** Analyzes portfolio health and trade history.

**Capabilities:**
- Portfolio summary (positions, P&L, exposure)
- Trade history retrieval
- Position sizing calculations
- Rebalancing recommendations

**Tools:**
| Tool | Description |
|------|-------------|
| `get_portfolio_summary(user_id)` | Portfolio positions and P&L |
| `get_trade_history(user_id, symbol)` | Past trade records |
| `calculate_position_size(capital, risk_pct, entry, stop)` | Position planning |

**Inputs:** User query about portfolio performance (e.g., "How is my portfolio doing?")
**Outputs:** Portfolio analysis with metrics and recommendations
**State Updates:**
- `portfolio_summary` — Portfolio data dictionary
- `performance` — Performance metrics
- `recommendations` — List of recommendation strings

### Memory Agent

**File:** `backend/app/agents/memory_agent.py`

**Purpose:** Stores and retrieves user context for personalization.

**Capabilities:**
- Extracts user preferences from conversation (trading style, risk tolerance, preferred symbols)
- Saves session context to Redis
- Retrieves relevant past memories for context enrichment
- User preference persistence (7-day TTL in Redis)

**Storage:**
- **Memories:** Redis key `agent:memory:{user_id}:session_{session_id}` (1-day TTL)
- **Preferences:** Redis key `agent:user_prefs:{user_id}` (7-day TTL)

**Inputs:** Full conversation state
**Outputs:** Relevant memories and user preferences
**State Updates:**
- `context_memories` — List of past memory entries (limited to 5)
- `user_preferences` — Dictionary of user preferences

### Alert Agent

**File:** `backend/app/agents/alert_agent.py`

**Purpose:** Evaluates and notifies about triggered alerts.

**Capabilities:**
- Checks active user alerts against current market data
- Evaluates price conditions (above, below, crossed_above, crossed_below)
- Evaluates indicator conditions
- Generates alert notifications

**Alert Conditions:**
| Function | Logic |
|----------|-------|
| `evaluate_price_alert(current_price, condition, threshold)` | Price comparison |
| `evaluate_indicator_alert(indicator_value, condition, threshold)` | Indicator comparison |

**Inputs:** User query about alerts (e.g., "Check my alerts")
**Outputs:** Triggered alert notifications and recommendations
**State Updates:**
- `triggered_alerts` — List of triggered alert dictionaries
- `alert_recommendations` — List of recommendation strings

---

## Workflow Examples

### Example 1: "Should I buy RELIANCE right now?"

```
Step 1: SUPERVISOR
  Input: "Should I buy RELIANCE right now?"
  Reasoning: "User wants a comprehensive analysis. Start with market data."
  Routes to: market_agent

Step 2: MARKET AGENT
  Action: get_stock_quote("RELIANCE")
  Result: Current price ₹2,845, change +0.83%, volume 4.5M
  Returns to: SUPERVISOR

Step 3: SUPERVISOR
  Reasoning: "Need technical analysis for trading decision."
  Routes to: technical_analysis_agent

Step 4: TECHNICAL ANALYSIS AGENT
  Actions: get_technical_analysis("RELIANCE")
  Result: RSI 62 (neutral), MACD bullish, BB within, Supertrend up
          Overall: Bullish (2/3 indicators)
  Returns to: SUPERVISOR

Step 5: SUPERVISOR
  Reasoning: "Check news sentiment for additional context."
  Routes to: news_agent

Step 6: NEWS AGENT
  Actions: get_news("RELIANCE"), get_market_summary()
  Result: "Positive sector outlook, no major company-specific news"
  Returns to: SUPERVISOR

Step 7: SUPERVISOR
  Reasoning: "Assess risk for a potential trade."
  Routes to: risk_agent

Step 8: RISK AGENT
  Action: calculate_position_size(capital=100000, risk=2%, entry=2845, stop=2700)
  Result: 14 shares, risk/reward analysis
  Returns to: SUPERVISOR

Step 9: SUPERVISOR
  Reasoning: "Comprehensive analysis complete. Compile final response."
  Routes to: FINISH

FINAL RESPONSE: Combines market data, technical analysis, news sentiment,
                 and risk assessment into a structured buy recommendation.
```

### Example 2: "What's my portfolio performance this month?"

```
Step 1: SUPERVISOR
  Input: "What's my portfolio performance this month?"
  Reasoning: "User wants portfolio data."
  Routes to: portfolio_agent

Step 2: PORTFOLIO AGENT
  Actions: get_portfolio_summary(user_id), get_trade_history(user_id)
  Result: Portfolio value, positions, recent trades
  Returns to: SUPERVISOR

Step 3: SUPERVISOR
  Reasoning: "User query answered. No additional agents needed."
  Routes to: FINISH

FINAL RESPONSE: Portfolio summary with P&L, top positions, and monthly return.
```

### Example 3: "Set an alert for TCS if it goes above ₹4,500"

```
Step 1: SUPERVISOR
  Input: "Set an alert for TCS if it goes above ₹4,500"
  Reasoning: "User wants to create an alert."
  Routes to: memory_agent

Step 2: MEMORY AGENT
  Action: Save user preference about TCS monitoring
  Result: Memory saved
  Returns to: SUPERVISOR

Step 3: SUPERVISOR
  Reasoning: "Route to alert agent for alert creation."
  Routes to: alert_agent

Step 4: ALERT AGENT
  Action: Evaluate alert condition
  Result: Alert configured for TCS > ₹4,500
  Returns to: SUPERVISOR

Step 5: SUPERVISOR
  Reasoning: "Alert has been set."
  Routes to: FINISH

FINAL RESPONSE: Confirmation that the alert has been created with
                 current price for reference.
```

### Example 4: "Why did HDFC drop today? What's the RSI?"

```
Step 1: SUPERVISOR
  Input: "Why did HDFC drop today? What's the RSI?"
  Reasoning: "Two independent needs: news and technical analysis."
  Routes to: news_agent

Step 2: NEWS AGENT
  Action: get_news("HDFC")
  Result: "HDFC down 2% on RBI regulatory concern news"
  Returns to: SUPERVISOR

Step 3: SUPERVISOR
  Reasoning: "News explains why. Now need RSI."
  Routes to: technical_analysis_agent

Step 4: TECHNICAL ANALYSIS AGENT
  Action: calculate_rsi("HDFC", period=14)
  Result: RSI 32, approaching oversold territory
  Returns to: SUPERVISOR

Step 5: SUPERVISOR
  Reasoning: "Both questions answered."
  Routes to: FINISH

FINAL RESPONSE: News context explaining the drop + RSI technical level
                 with trading implications.
```

---

## State Management

### AgentState TypedDict

The entire graph state is carried in a single `AgentState` TypedDict. Each agent reads from and writes to this shared state.

```
AgentState
├── messages: list[dict]              # Conversation history (user + assistant)
├── current_agent: str | None         # Supervisor's routing decision
├── session_id: str                   # Chat session identifier
├── user_id: str                      # User identifier
├── context: dict                     # Session context (from Redis)
├── agent_outputs: dict               # Accumulated outputs keyed by agent name
├── final_response: str | None        # Final compiled response
├── iteration_count: int              # Loop prevention counter
│
├── [Technical Agent Fields]
│   ├── technical_summary: str | None
│   ├── key_levels: list[float] | None
│   ├── trend_direction: str | None
│   └── indicators: dict | None
│
├── [News Agent Fields]
│   ├── news_summary: str | None
│   ├── sentiment_score: float | None
│   └── key_events: list[str] | None
│
├── [Risk Agent Fields]
│   ├── risk_assessment: str | None
│   ├── suggested_position_size: int | None
│   ├── stop_loss: float | None
│   └── risk_reward_ratio: float | None
│
├── [Portfolio Agent Fields]
│   ├── portfolio_summary: dict | None
│   ├── performance: dict | None
│   └── recommendations: list[str] | None
│
├── [Memory Agent Fields]
│   ├── context_memories: list[dict] | None
│   └── user_preferences: dict | None
│
└── [Alert Agent Fields]
    ├── triggered_alerts: list[dict] | None
    └── alert_recommendations: list[str] | None
```

### Redis Session Persistence

Session state is persisted to Redis under key `agent:session:{user_id}:{session_id}` with 1-hour TTL:

```json
{
  "session_id": "abc-123",
  "user_id": "user-uuid",
  "created_at": "2026-06-08T10:00:00Z",
  "context": {},
  "user_preferences": {},
  "context_memories": [
    {
      "timestamp": "2026-06-08T10:00:00Z",
      "session_id": "abc-123",
      "query": "I prefer aggressive trading",
      "summary": "User prefers aggressive trading style with high risk tolerance"
    }
  ],
  "messages": [
    {"role": "user", "content": "Should I buy RELIANCE?", "timestamp": "..."},
    {"role": "assistant", "content": "...", "timestamp": "..."}
  ]
}
```

---

## Tool Registry

All tools are defined in `backend/app/agents/tools.py` using the `@tool` decorator from LangChain. Tools are organized by agent:

### Market Tools
| Tool | Source |
|------|--------|
| `get_stock_quote` | `upstox_client.get_quote()` |
| `get_historical_candles` | `upstox_client.get_candles()` |
| `get_option_chain` | `upstox_client.get_option_chain()` |
| `get_market_depth` | `upstox_client.get_market_depth()` |
| `search_symbols` | `upstox_client.search_symbols()` |

### Technical Tools
| Tool | Source |
|------|--------|
| `calculate_rsi` | `technical_analysis.calculate_rsi()` |
| `calculate_macd` | `technical_analysis.calculate_macd()` |
| `calculate_bollinger_bands` | `technical_analysis.calculate_bollinger_bands()` |
| `calculate_supertrend` | `technical_analysis.calculate_supertrend()` |
| `get_technical_analysis` | `technical_analysis.calculate_all()` |

### Risk Tools
| Tool | Source |
|------|--------|
| `calculate_position_size` | `risk_manager.calculate_position_size()` |
| `calculate_risk_reward` | `risk_manager.calculate_risk_reward()` |

### Portfolio Tools
| Tool | Source |
|------|--------|
| `get_portfolio_summary` | DB query (stub in tools, actual via REST API) |
| `get_trade_history` | DB query (stub in tools, actual via REST API) |
| `calculate_position_size` | `risk_manager.calculate_position_size()` (shared) |

### News Tools
| Tool | Source |
|------|--------|
| `get_news` | News API stub (returns placeholder text) |
| `get_market_summary` | Market summary stub (returns placeholder text) |
