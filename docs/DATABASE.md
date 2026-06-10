# Database Schema

**Database:** PostgreSQL 16 with pgvector extension\
**ORM:** SQLAlchemy 2.0 (async)\
**Migrations:** Alembic

---

## Entity Relationship Diagram

```
┌──────────────────┐       ┌──────────────────┐       ┌──────────────────┐
│      users       │       │    sessions      │       │  chat_histories  │
├──────────────────┤       ├──────────────────┤       ├──────────────────┤
│ id (PK, UUID)    │──┐    │ id (PK, UUID)    │       │ id (PK, UUID)    │
│ email (UQ, IX)   │  │    │ user_id (FK, IX) │──┐    │ user_id (FK, IX) │──┐
│ username (UQ, IX)│  │    │ refresh_token    │  │    │ session_id (IX)  │  │
│ hashed_password  │  │    │ expires_at       │  │    │ role (enum)      │  │
│ full_name        │  │    │ user_agent       │  │    │ content          │  │
│ is_active        │  │    │ ip_address       │  │    │ doc_metadata     │  │
│ is_superuser     │  │    │ is_active        │  │    │ tokens_used      │  │
│ trading_style    │  │    │ created_at       │  │    │ model            │  │
│ risk_profile     │  │    │ updated_at       │  │    │ created_at       │  │
│ preferences      │  │    └──────────────────┘  │    │ updated_at       │  │
│ created_at       │  │                          │    └──────────────────┘  │
│ updated_at       │  │                          │                          │
└──────────────────┘  │                          │                          │
                      │                          │                          │
┌──────────────────┐  │  ┌──────────────────┐    │  ┌──────────────────┐   │
│   watchlists     │  │  │  watchlist_items │    │  │  agent_logs      │   │
├──────────────────┤  │  ├──────────────────┤    │  ├──────────────────┤   │
│ id (PK, UUID)    │  │  │ id (PK, UUID)    │    │  │ id (PK, UUID)    │   │
│ user_id (FK, IX) │──┘  │ watchlist_id(FK) │    │  │ user_id (FK, IX) │───┘
│ name             │     │ symbol           │    │  │ session_id (IX)  │
│ description      │     │ exchange         │    │  │ agent_name       │
│ is_default       │     │ notes            │    │  │ action           │
│ created_at       │     │ added_at         │    │  │ input_data       │
│ updated_at       │     │ created_at       │    │  │ output_data      │
└──────────────────┘     │ updated_at       │    │  │ tokens_used      │
                         └──────────────────┘    │  │ duration_ms      │
┌──────────────────┐       ┌──────────────────┐   │  │ created_at       │
│   portfolios     │       │   positions      │   │  │ updated_at       │
├──────────────────┤       ├──────────────────┤   │  └──────────────────┘
│ id (PK, UUID)    │──┐    │ id (PK, UUID)    │   │
│ user_id (FK, IX) │  │    │ portfolio_id(FK) │───┘  ┌──────────────────┐
│ name             │  │    │ symbol           │       │     trades       │
│ total_invested   │  │    │ quantity         │       ├──────────────────┤
│ current_value    │  │    │ avg_price        │       │ id (PK, UUID)    │
│ pnl              │  │    │ current_price    │       │ portfolio_id(FK) │──┐
│ created_at       │  │    │ pnl              │       │ user_id (FK, IX) │  │
│ updated_at       │  │    │ pnl_percentage   │       │ symbol           │  │
└──────────────────┘  │    │ created_at       │       │ trade_type (enum)│  │
                      │    │ updated_at       │       │ quantity         │  │
                      │    └──────────────────┘       │ price            │  │
                      │                               │ total            │  │
                      │                               │ fees             │  │
                      │                               │ notes            │  │
                      │                               │ trade_date       │  │
                      │                               │ created_at       │  │
                      │                               │ updated_at       │  │
                      │                               └──────────────────┘  │
                      │                                                      │
┌──────────────────┐  │  ┌──────────────────┐  ┌──────────────────┐        │
│     alerts       │  │  │   documents      │  │ document_chunks  │        │
├──────────────────┤  │  ├──────────────────┤  ├──────────────────┤        │
│ id (PK, UUID)    │  │  │ id (PK, UUID)    │  │ id (PK, UUID)    │        │
│ user_id (FK, IX) │──┘  │ title            │  │ document_id(FK)  │        │
│ symbol           │     │ source           │  │ chunk_index      │        │
│ alert_type (enum)│     │ doc_type         │  │ content          │        │
│ condition (enum) │     │ content          │  │ embedding (vec)  │        │
│ value            │     │ doc_metadata     │  │ doc_metadata     │        │
│ indicator_type   │     │ created_at       │  └──────────────────┘        │
│ is_active        │     │ updated_at       │                               │
│ triggered_at     │     └──────────────────┘                               │
│ created_at       │                                                       │
│ updated_at       │                                                       │
└──────────────────┘                                                       │
                                                                            │
┌──────────────────────────────────────────────────────────────────────────┘
│
```

### Relationship Summary

| Parent | Child | Type |
|--------|-------|------|
| `users` | `sessions` | One-to-Many (cascade delete) |
| `users` | `chat_histories` | One-to-Many (cascade delete) |
| `users` | `watchlists` | One-to-Many (cascade delete) |
| `users` | `alerts` | One-to-Many (cascade delete) |
| `users` | `portfolios` | One-to-Many (cascade delete) |
| `users` | `trades` | One-to-Many (cascade delete) |
| `users` | `agent_logs` | One-to-Many (cascade delete) |
| `watchlists` | `watchlist_items` | One-to-Many (cascade delete) |
| `portfolios` | `positions` | One-to-Many (cascade delete) |
| `portfolios` | `trades` | One-to-Many (cascade delete) |
| `documents` | `document_chunks` | One-to-Many (cascade delete) |

---

## Tables

### users

User accounts with authentication and trading preferences.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `email` | `VARCHAR(255)` | NOT NULL, UNIQUE, INDEX | |
| `username` | `VARCHAR(100)` | NOT NULL, UNIQUE, INDEX | |
| `hashed_password` | `VARCHAR(255)` | NOT NULL | |
| `full_name` | `VARCHAR(255)` | NULLABLE | |
| `is_active` | `BOOLEAN` | NOT NULL | `true` |
| `is_superuser` | `BOOLEAN` | NOT NULL | `false` |
| `trading_style` | `JSONB` | NULLABLE | `{}` |
| `risk_profile` | `JSONB` | NULLABLE | `{}` |
| `preferences` | `JSONB` | NULLABLE | `{}` |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

**Relationships:**
- `sessions` → `Session[]` (cascade delete)
- `chat_histories` → `ChatHistory[]` (cascade delete)
- `watchlists` → `Watchlist[]` (cascade delete)
- `alerts` → `Alert[]` (cascade delete)
- `portfolios` → `Portfolio[]` (cascade delete)
- `trades` → `Trade[]` (cascade delete)
- `agent_logs` → `AgentLog[]` (cascade delete)

### sessions

JWT refresh token management with device tracking.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `user_id` | `UUID` | FK → users.id, NOT NULL, INDEX | |
| `refresh_token` | `VARCHAR(500)` | NOT NULL | |
| `expires_at` | `TIMESTAMPTZ` | NOT NULL | |
| `user_agent` | `VARCHAR(500)` | NULLABLE | |
| `ip_address` | `VARCHAR(45)` | NULLABLE | |
| `is_active` | `BOOLEAN` | NOT NULL | `true` |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

### chat_histories

Conversation history for chat sessions.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `user_id` | `UUID` | FK → users.id, NOT NULL, INDEX | |
| `session_id` | `VARCHAR(100)` | NOT NULL, INDEX | |
| `role` | `chat_role` (ENUM) | NOT NULL | |
| `content` | `TEXT` | NOT NULL | |
| `doc_metadata` | `JSONB` | NULLABLE | `{}` |
| `tokens_used` | `INTEGER` | NULLABLE | |
| `model` | `VARCHAR(100)` | NULLABLE | |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

**Enum `chat_role`:** `user`, `assistant`, `system`

### watchlists

Named collections of symbols for monitoring.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `user_id` | `UUID` | FK → users.id, NOT NULL, INDEX | |
| `name` | `VARCHAR(200)` | NOT NULL | |
| `description` | `TEXT` | NULLABLE | |
| `is_default` | `BOOLEAN` | NOT NULL | `false` |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

### watchlist_items

Individual symbols within a watchlist.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `watchlist_id` | `UUID` | FK → watchlists.id, NOT NULL, INDEX | |
| `symbol` | `VARCHAR(20)` | NOT NULL | |
| `exchange` | `VARCHAR(50)` | NULLABLE | |
| `notes` | `TEXT` | NULLABLE | |
| `added_at` | `TIMESTAMPTZ` | NOT NULL | |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

### portfolios

Trading portfolios that group positions and trades.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `user_id` | `UUID` | FK → users.id, NOT NULL, INDEX | |
| `name` | `VARCHAR(200)` | NOT NULL | |
| `total_invested` | `FLOAT` | NOT NULL | `0.0` |
| `current_value` | `FLOAT` | NOT NULL | `0.0` |
| `pnl` | `FLOAT` | NOT NULL | `0.0` |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

### positions

Open positions within a portfolio.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `portfolio_id` | `UUID` | FK → portfolios.id, NOT NULL, INDEX | |
| `symbol` | `VARCHAR(20)` | NOT NULL | |
| `quantity` | `INTEGER` | NOT NULL | `0` |
| `avg_price` | `FLOAT` | NOT NULL | `0.0` |
| `current_price` | `FLOAT` | NOT NULL | `0.0` |
| `pnl` | `FLOAT` | NOT NULL | `0.0` |
| `pnl_percentage` | `FLOAT` | NOT NULL | `0.0` |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

### trades

Individual trade records.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `portfolio_id` | `UUID` | FK → portfolios.id, NOT NULL, INDEX | |
| `user_id` | `UUID` | FK → users.id, NOT NULL, INDEX | |
| `symbol` | `VARCHAR(20)` | NOT NULL | |
| `trade_type` | `trade_type` (ENUM) | NOT NULL | |
| `quantity` | `INTEGER` | NOT NULL | |
| `price` | `FLOAT` | NOT NULL | |
| `total` | `FLOAT` | NOT NULL | |
| `fees` | `FLOAT` | NULLABLE | `0.0` |
| `notes` | `TEXT` | NULLABLE | |
| `trade_date` | `TIMESTAMPTZ` | NOT NULL | |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

**Enum `trade_type`:** `buy`, `sell`

### alerts

Configurable price, indicator, and breakout alerts.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `user_id` | `UUID` | FK → users.id, NOT NULL, INDEX | |
| `symbol` | `VARCHAR(20)` | NOT NULL | |
| `alert_type` | `alert_type` (ENUM) | NOT NULL | |
| `condition` | `alert_condition` (ENUM) | NOT NULL | |
| `value` | `FLOAT` | NOT NULL | |
| `indicator_type` | `VARCHAR(50)` | NULLABLE | |
| `is_active` | `BOOLEAN` | NOT NULL | `true` |
| `triggered_at` | `TIMESTAMPTZ` | NULLABLE | |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

**Enum `alert_type`:** `price`, `indicator`, `breakout`\
**Enum `alert_condition`:** `above`, `below`, `crosses`, `crosses_above`, `crosses_below`

### documents

Uploaded documents for the RAG system.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `title` | `VARCHAR(500)` | NOT NULL | |
| `source` | `VARCHAR(200)` | NULLABLE | |
| `doc_type` | `VARCHAR(50)` | NULLABLE | |
| `content` | `TEXT` | NOT NULL | |
| `doc_metadata` | `JSONB` | NULLABLE | `{}` |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

### document_chunks

Text chunks with vector embeddings for semantic search.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `document_id` | `UUID` | FK → documents.id, NOT NULL, INDEX | |
| `chunk_index` | `INTEGER` | NOT NULL | |
| `content` | `TEXT` | NOT NULL | |
| `embedding` | `VECTOR(1536)` | NULLABLE | |
| `doc_metadata` | `JSONB` | NULLABLE | `{}` |

**Vector:** `VECTOR(1536)` — OpenAI `text-embedding-3-small` embedding dimension.

### agent_logs

Audit log for agent activity.

| Column | Type | Constraints | Default |
|--------|------|-------------|---------|
| `id` | `UUID` | PK | `uuid.uuid4()` |
| `session_id` | `VARCHAR(100)` | NOT NULL, INDEX | |
| `user_id` | `UUID` | FK → users.id, NOT NULL, INDEX | |
| `agent_name` | `VARCHAR(100)` | NOT NULL | |
| `action` | `VARCHAR(200)` | NOT NULL | |
| `input_data` | `JSONB` | NULLABLE | `{}` |
| `output_data` | `JSONB` | NULLABLE | `{}` |
| `tokens_used` | `INTEGER` | NULLABLE | |
| `duration_ms` | `FLOAT` | NULLABLE | |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` |

---

## Indexes

All tables with `user_id` foreign keys have B-tree indexes on that column for efficient user-scoped queries.

| Table | Index | Column(s) | Type |
|-------|-------|-----------|------|
| `users` | `ix_users_email` | `email` | UNIQUE B-tree |
| `users` | `ix_users_username` | `username` | UNIQUE B-tree |
| `chat_histories` | `ix_chat_histories_session_id` | `session_id` | B-tree |
| `document_chunks` | `ix_document_chunks_embedding` | `embedding` | IVFFlat (pgvector) |

All `created_at` columns have implicit default sort ordering.

---

## pgvector Setup

The `init-db.sql` script runs on first database initialization:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;
```

**Extensions:**
- `vector` — Enables the `VECTOR(n)` data type and distance operators (`<=>` for cosine distance)
- `uuid-ossp` — UUID generation functions
- `pg_trgm` — Trigram text search for keyword-based retrieval

### Vector Index

For production, create an IVFFlat index on the embedding column for efficient approximate nearest neighbor search:

```sql
CREATE INDEX ix_document_chunks_embedding
ON document_chunks
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

Number of lists should be approximately `sqrt(n)` where `n` is the expected number of rows. For smaller datasets (< 10K rows), a brute-force exact search may be acceptable without the index.

### Distance Operators

pgvector supports three distance operators:

| Operator | Function | Use Case |
|----------|----------|----------|
| `<=>` | Cosine distance | Default for OpenAI embeddings with L2 normalization |
| `<#>` | Negative inner product | Alternative similarity measure |
| `<->` | L2 distance | Euclidean distance between vectors |

The RAG system uses cosine distance (`<=>`) with L2-normalized embeddings from `EmbeddingService._normalize()`.

---

## Migrations

Alembic is configured in `backend/alembic/`:

```bash
cd backend

# Create a new migration
alembic revision --autogenerate -m "description"

# Run migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

Configuration:
- `alembic.ini` — Database URL and migration path
- `alembic/env.py` — SQLAlchemy model import and metadata configuration
