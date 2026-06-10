# API Reference

Base URL: `/api/v1`

When `DEBUG=true`, interactive docs are available at `/docs` (Swagger) and `/redoc` (ReDoc).

---

## Authentication

### POST /auth/signup

Create a new user account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "username": "trader42",
  "password": "SecureP@ss123",
  "full_name": "Jane Trader"
}
```

**Response (201):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### POST /auth/login

Authenticate with email/username and password.

**Request Body:**
```json
{
  "email_or_username": "trader42",
  "password": "SecureP@ss123"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### POST /auth/refresh

Refresh an expired access token using a valid refresh token.

**Request Body:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### POST /auth/logout

Invalidate the current refresh token.

**Request Body:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response:** 204 No Content

### GET /auth/me

Get the current authenticated user's profile.

**Response (200):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "username": "trader42",
  "full_name": "Jane Trader",
  "is_active": true,
  "trading_style": {},
  "risk_profile": {},
  "preferences": {},
  "created_at": "2026-06-08T10:00:00Z",
  "updated_at": "2026-06-08T10:00:00Z"
}
```

### PATCH /auth/me

Update the current user's profile.

**Request Body:**
```json
{
  "email": "newemail@example.com",
  "full_name": "Jane Updated"
}
```

**Response (200):** Updated user object.

---

## Chat

### POST /chat/sessions

Create a new chat session.

**Request Body:**
```json
{
  "session_id": "optional-custom-id"
}
```

**Response (201):**
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "created_at": null
}
```

### GET /chat/sessions

List all chat sessions for the current user.

**Response (200):**
```json
[
  {"session_id": "abc-123", "created_at": null},
  {"session_id": "def-456", "created_at": null}
]
```

### DELETE /chat/sessions/{session_id}

Delete a chat session and all its messages.

**Response:** 204 No Content

### GET /chat/sessions/{session_id}/messages

Retrieve all messages in a session.

**Response (200):**
```json
{
  "messages": [
    {
      "id": "msg-001",
      "role": "user",
      "content": "What is RELIANCE doing today?",
      "created_at": "2026-06-08T10:00:00Z"
    },
    {
      "id": "msg-002",
      "role": "assistant",
      "content": "RELIANCE is currently trading at ₹2,845...",
      "created_at": "2026-06-08T10:00:05Z"
    }
  ]
}
```

### POST /chat/send

Send a message and get an agent-processed response.

**Request Body:**
```json
{
  "session_id": "abc-123",
  "message": "Should I buy RELIANCE? Analyze technicals."
}
```

**Response (200):**
```json
{
  "message": "Based on technical analysis of RELIANCE:\n\n**Trend:** Bullish\n**RSI (14):** 62.4 (neutral)\n**MACD:** Bullish crossover detected\n**Bollinger Bands:** Price within bands\n**Supertrend:** Up\n\n**Overall Signal:** Bullish (2/3 indicators)\n\n**Recommendation:** The technical outlook is positive...",
  "session_id": "abc-123",
  "tokens_used": 842
}
```

### POST /chat/stream

Send a message and receive the response as a Server-Sent Events (SSE) stream.

**Request Body:**
```json
{
  "session_id": "abc-123",
  "message": "What's the market outlook?"
}
```

**Response:** SSE stream with events:
```
event: chunk
data: {"content": "Based on"}

event: chunk
data: {"content": " current market"}

event: done
data: {"session_id": "abc-123"}
```

### WebSocket /chat/ws/{session_id}

Real-time bidirectional chat via WebSocket.

**Connection:**
```javascript
const ws = new WebSocket("ws://localhost:8000/api/v1/chat/ws/session-123");
```

**Initial auth message:**
```json
{"token": "eyJhbGciOiJIUzI1NiIs..."}
```

**Server sends:**
```json
{"event": "connected", "session_id": "session-123"}
```

**Send message:**
```json
{"message": "Analyze HDFC Bank"}
```

**Receive chunks:**
```json
{"event": "chunk", "content": "HDFC Bank is trading at..."}
{"event": "done", "session_id": "session-123"}
```

---

## Market Data

### GET /market/quote/{symbol}

Get real-time quote for a symbol.

**Parameters:**
- `exchange` (optional): Exchange code (e.g., NSE, BSE)

**Response (200):**
```json
{
  "symbol": "RELIANCE",
  "company_name": "Reliance Industries Ltd",
  "exchange": "NSE",
  "last_price": 2845.50,
  "change": 23.45,
  "change_percent": 0.83,
  "open": 2825.00,
  "high": 2855.00,
  "low": 2820.00,
  "close": 2822.05,
  "volume": 4523187,
  "bid": 2845.00,
  "ask": 2846.00,
  "timestamp": "2026-06-08T10:30:00Z"
}
```

### GET /market/candles/{symbol}

Get historical OHLCV candle data.

**Parameters:**
- `interval`: Candle interval (`1m`, `5m`, `15m`, `30m`, `1h`, `4h`, `1d`, `1w`)
- `from` (optional): Start datetime
- `to` (optional): End datetime
- `exchange` (optional): Exchange code

**Response (200):**
```json
{
  "symbol": "RELIANCE",
  "interval": "1d",
  "candles": [
    {
      "timestamp": "2026-06-01T00:00:00Z",
      "open": 2800.00,
      "high": 2850.00,
      "low": 2795.00,
      "close": 2845.50,
      "volume": 5123000
    }
  ]
}
```

### GET /market/option-chain/{symbol}

Get option chain data.

**Parameters:**
- `expiry` (optional): Expiry date
- `exchange` (optional): Exchange code

**Response (200):**
```json
{
  "symbol": "NIFTY",
  "expiry": "2026-06-25",
  "calls": [
    {
      "strike": 23000,
      "ltp": 125.50,
      "change": 5.20,
      "oi": 2450000,
      "volume": 85000
    }
  ],
  "puts": [
    {
      "strike": 23000,
      "ltp": 98.30,
      "change": -3.10,
      "oi": 3120000,
      "volume": 72000
    }
  ]
}
```

### GET /market/depth/{symbol}

Get market depth (order book).

**Parameters:**
- `exchange` (optional): Exchange code

**Response (200):**
```json
{
  "symbol": "RELIANCE",
  "bids": [
    {"price": 2845.00, "quantity": 250, "orders": 5},
    {"price": 2844.50, "quantity": 180, "orders": 3}
  ],
  "asks": [
    {"price": 2846.00, "quantity": 300, "orders": 7},
    {"price": 2846.50, "quantity": 150, "orders": 4}
  ],
  "timestamp": "2026-06-08T10:30:00Z"
}
```

### GET /market/indicator/{symbol}

Calculate a technical indicator.

**Parameters:**
- `indicator`: One of `SMA`, `EMA`, `RSI`, `MACD`, `BB`
- `interval` (default: `1d`): Candle interval
- `period` (default: `14`): Indicator period
- `exchange` (optional): Exchange code

**Response (200):**
```json
{
  "symbol": "RELIANCE",
  "indicator": "RSI",
  "period": 14,
  "interval": "1d",
  "value": 62.45,
  "signal": "neutral",
  "current_price": 2845.50
}
```

### GET /market/search

Search for symbols by name/query.

**Parameters:**
- `q`: Search query (1-100 characters)
- `exchange` (optional): Exchange code

**Response (200):**
```json
[
  {
    "symbol": "RELIANCE",
    "company_name": "Reliance Industries Ltd",
    "exchange": "NSE"
  },
  {
    "symbol": "RELIANCEP1",
    "company_name": "Reliance Industries Ltd - Partly Paid",
    "exchange": "NSE"
  }
]
```

---

## Watchlists

### POST /watchlist

Create a new watchlist.

**Request Body:**
```json
{
  "name": "Tech Stocks",
  "description": "My tech stock watchlist",
  "is_default": false
}
```

**Response (201):**
```json
{
  "id": "wl-001",
  "name": "Tech Stocks",
  "description": "My tech stock watchlist",
  "is_default": false,
  "items": [],
  "created_at": "2026-06-08T10:00:00Z",
  "updated_at": "2026-06-08T10:00:00Z"
}
```

### GET /watchlist

List all watchlists for the current user.

**Response (200):**
```json
[
  {
    "id": "wl-001",
    "name": "Tech Stocks",
    "description": "My tech stock watchlist",
    "is_default": false,
    "items": [
      {
        "id": "item-001",
        "symbol": "INFY",
        "exchange": "NSE",
        "notes": null,
        "added_at": "2026-06-08T10:00:00Z"
      }
    ],
    "created_at": "2026-06-08T10:00:00Z",
    "updated_at": "2026-06-08T10:00:00Z"
  }
]
```

### GET /watchlist/{watchlist_id}

Get a specific watchlist with items.

### PUT /watchlist/{watchlist_id}

Update a watchlist.

### DELETE /watchlist/{watchlist_id}

Delete a watchlist.

**Response:** 204 No Content

### POST /watchlist/{watchlist_id}/items

Add a symbol to a watchlist.

**Request Body:**
```json
{
  "symbol": "TCS",
  "exchange": "NSE",
  "notes": "Watching for breakout"
}
```

**Response (201):**
```json
{"detail": "Symbol added to watchlist"}
```

### DELETE /watchlist/{watchlist_id}/items/{item_id}

Remove a symbol from a watchlist.

**Response:** 204 No Content

---

## Portfolio

### POST /portfolio

Create a new portfolio.

**Request Body:**
```json
{
  "name": "My Trading Portfolio"
}
```

**Response (201):**
```json
{
  "id": "pf-001",
  "name": "My Trading Portfolio",
  "total_invested": 0,
  "current_value": 0,
  "pnl": 0,
  "positions": [],
  "created_at": "2026-06-08T10:00:00Z",
  "updated_at": "2026-06-08T10:00:00Z"
}
```

### GET /portfolio

List all portfolios for the current user.

### GET /portfolio/{portfolio_id}

Get portfolio details with positions.

### PUT /portfolio/{portfolio_id}

Update portfolio name.

### DELETE /portfolio/{portfolio_id}

Delete a portfolio.

**Response:** 204 No Content

### POST /portfolio/{portfolio_id}/positions

Add or update a position in the portfolio.

**Request Body:**
```json
{
  "symbol": "RELIANCE",
  "quantity": 10,
  "avg_price": 2800.00
}
```

**Response (201):**
```json
{
  "id": "pos-001",
  "symbol": "RELIANCE",
  "quantity": 10,
  "avg_price": 2800.00,
  "current_price": 2845.50,
  "pnl": 455.00,
  "pnl_percentage": 1.62
}
```

### PATCH /portfolio/{portfolio_id}/positions/{position_id}

Update position current price (e.g., for mark-to-market).

**Request Body:**
```json
{
  "current_price": 2900.00
}
```

### DELETE /portfolio/{portfolio_id}/positions/{position_id}

Close a position.

**Response:** 204 No Content

### GET /portfolio/{portfolio_id}/analytics

Get portfolio performance analytics.

**Response (200):**
```json
{
  "total_invested": 28000.00,
  "current_value": 29455.00,
  "total_pnl": 1455.00,
  "total_return_pct": 5.20,
  "win_rate": 62.50,
  "avg_return": 0.0142,
  "profit_factor": 2.15,
  "sharpe_ratio": 1.45,
  "max_drawdown": 3.80,
  "total_trades": 24,
  "winning_trades": 15,
  "losing_trades": 9
}
```

---

## Trades

### POST /trades

Record a new trade.

**Request Body:**
```json
{
  "portfolio_id": "pf-001",
  "symbol": "RELIANCE",
  "trade_type": "buy",
  "quantity": 10,
  "price": 2800.00,
  "fees": 45.00,
  "notes": "Breakout entry",
  "trade_date": "2026-06-08T09:30:00Z"
}
```

**Response (201):**
```json
{
  "id": "tr-001",
  "portfolio_id": "pf-001",
  "symbol": "RELIANCE",
  "trade_type": "buy",
  "quantity": 10,
  "price": 2800.00,
  "total": 28000.00,
  "fees": 45.00,
  "notes": "Breakout entry",
  "trade_date": "2026-06-08T09:30:00Z",
  "created_at": "2026-06-08T10:00:00Z"
}
```

### GET /trades

List trades with optional filters.

**Parameters:**
- `symbol` (optional): Filter by symbol
- `trade_type` (optional): Filter by type (`buy`, `sell`)
- `from` (optional): Start date
- `to` (optional): End date
- `skip` (default: 0): Pagination offset
- `limit` (default: 50, max: 200): Page size

**Response (200):**
```json
{
  "trades": [ ... ],
  "total": 42
}
```

### GET /trades/{trade_id}

Get a specific trade.

### PUT /trades/{trade_id}

Update a trade.

### DELETE /trades/{trade_id}

Delete a trade.

**Response:** 204 No Content

### GET /trades/analytics

Get overall trade analytics.

**Response (200):**
```json
{
  "total_trades": 42,
  "winning_trades": 26,
  "losing_trades": 16,
  "win_rate": 61.90,
  "avg_return": 0.0185,
  "profit_factor": 2.34,
  "sharpe_ratio": 1.62,
  "max_drawdown": 4.25,
  "total_pnl": 12500.00,
  "total_fees": 890.00,
  "avg_trade_size": 35000.00
}
```

---

## Alerts

### POST /alerts

Create a new price or indicator alert.

**Request Body:**
```json
{
  "symbol": "RELIANCE",
  "alert_type": "price",
  "condition": "above",
  "value": 3000.00,
  "indicator_type": null
}
```

`alert_type`: `price`, `indicator`, `breakout`\
`condition`: `above`, `below`, `crosses`, `crosses_above`, `crosses_below`

**Response (201):**
```json
{
  "id": "al-001",
  "symbol": "RELIANCE",
  "alert_type": "price",
  "condition": "above",
  "value": 3000.00,
  "indicator_type": null,
  "is_active": true,
  "triggered_at": null,
  "created_at": "2026-06-08T10:00:00Z",
  "updated_at": "2026-06-08T10:00:00Z"
}
```

### GET /alerts

List all alerts for the current user.

**Parameters:**
- `is_active` (optional): Filter by active status

### PATCH /alerts/{alert_id}

Update an alert.

### DELETE /alerts/{alert_id}

Delete an alert.

**Response:** 204 No Content

### POST /alerts/{alert_id}/toggle

Toggle an alert's active status.

### GET /alerts/check

Check all active alerts against current market prices and return any triggered alerts.

**Response (200):**
```json
[
  {
    "id": "al-001",
    "symbol": "RELIANCE",
    "alert_type": "price",
    "condition": "above",
    "value": 3000.00,
    "is_active": false,
    "triggered_at": "2026-06-08T11:00:00Z"
  }
]
```

---

## Documents

### POST /documents/upload

Upload a document for RAG indexing.

**Supported file types:** `.txt`, `.md`, `.pdf`, `.csv`, `.json`, `.html`

**Request:** `multipart/form-data` with file field `file`

**Response (201):**
```json
{
  "id": "doc-001",
  "title": "trading_strategy.txt",
  "source": "trading_strategy.txt",
  "doc_type": "txt",
  "content": "...",
  "chunks": [
    {
      "id": "chunk-001",
      "document_id": "doc-001",
      "chunk_index": 0,
      "content": "...",
      "embedding": null,
      "doc_metadata": {"source": "trading_strategy.txt"}
    }
  ],
  "created_at": "2026-06-08T10:00:00Z",
  "updated_at": "2026-06-08T10:00:00Z"
}
```

### GET /documents

List all uploaded documents.

### DELETE /documents/{document_id}

Delete a document and its chunks.

**Response:** 204 No Content

### POST /documents/search

Search documents using keyword matching.

**Request Body:**
```json
{
  "query": "moving average crossover",
  "doc_type": null,
  "top_k": 5
}
```

**Response (200):**
```json
{
  "results": [
    {
      "id": "chunk-001",
      "document_id": "doc-001",
      "content": "Moving average crossover strategy...",
      "score": 15.2,
      "metadata": {"source": "trading_strategy.txt"}
    }
  ]
}
```

---

## Health

### GET /health

Basic service health check.

**Response (200):**
```json
{
  "status": "ok",
  "service": "trading-copilot",
  "version": "1.0.0",
  "timestamp": "2026-06-08T10:00:00Z"
}
```

### GET /health/db

Database connectivity check.

**Response (200):**
```json
{
  "status": "ok",
  "database": "connected"
}
```

### GET /health/redis

Redis connectivity check.

**Response (200):**
```json
{
  "status": "ok",
  "redis": "connected"
}
```

---

## WebSocket Endpoints

### Chat WebSocket

```
ws://host/api/v1/chat/ws/{session_id}
```

Bidirectional streaming chat. First message must contain JWT token for authentication. Subsequent messages contain user queries. Server streams token chunks in real-time.

### WebSocket Manager (Internal)

The `ConnectionManager` class in `app/websocket/manager.py` provides the following streaming capabilities used internally:

- **Chat streaming** - Stream agent responses token-by-token
- **Market data streaming** - Poll quote data every 5 seconds for subscribed symbols
- **Alert streaming** - Poll for new triggered alerts every 5 seconds
- **Portfolio streaming** - Poll for position/trade updates every 5 seconds
- **Keep-alive** - Sends `{"event": "ping"}` every 30 seconds

These internal WebSocket endpoints are not exposed as REST endpoints but are used by the frontend for real-time data feeds.
