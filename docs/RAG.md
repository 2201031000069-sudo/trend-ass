# Retrieval-Augmented Generation System

## Overview

The RAG (Retrieval-Augmented Generation) system enables the trading copilot to answer questions based on user-uploaded documents. It supports semantic search over document chunks using vector embeddings stored in pgvector, with a hybrid retrieval strategy that combines vector similarity with keyword matching.

### Pipeline

```
Document Upload → Chunking → Embedding → pgvector Storage
                                                     ↓
User Query → Embedding → Hybrid Search → Context Assembly → LLM Answer
```

### Components

| Component | File | Purpose |
|-----------|------|---------|
| `EmbeddingService` | `backend/app/rag/embedding.py` | OpenAI embedding generation with retry logic |
| `Ingestor` | `backend/app/rag/ingestion.py` | Document chunking and ingestion pipeline |
| `Retriever` | `backend/app/rag/retriever.py` | Vector + hybrid document retrieval |
| `RagQA` | `backend/app/rag/qa.py` | Question answering with source citation |

---

## Document Pipeline

### Supported File Types

| Extension | Type |
|-----------|------|
| `.txt` | Plain text |
| `.md` | Markdown |
| `.pdf` | PDF document |
| `.csv` | CSV data |
| `.json` | JSON data |
| `.html` | HTML document |

### Ingestion Flow

```
Upload (POST /api/v1/documents/upload)
  → Validate file extension
  → Read and decode content (UTF-8)
  → Create Document record in PostgreSQL
  → Chunk text using RecursiveCharacterTextSplitter
  → Create DocumentChunk records
  → Compute embeddings for all chunks via OpenAI API
  → Store embeddings in the embedding column (VECTOR(1536))
  → Return Document with chunks
```

### Chunking Strategy

The `Ingestor` uses LangChain's `RecursiveCharacterTextSplitter`:

```python
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    separators=["\n\n", "\n", ".", " ", ""],
)
```

- **Chunk size:** 1000 characters
- **Overlap:** 200 characters (20%) to maintain context across chunk boundaries
- **Separators:** Split on paragraph breaks first, then newlines, then sentences, then words

The `documents.py` endpoint also has a legacy `_chunk_text` function that splits by words (500 words, 50 overlap) for basic keyword search without embeddings.

---

## Embedding Model

**Provider:** OpenAI\
**Model:** `text-embedding-3-small`\
**Dimensions:** 1536\
**Normalization:** L2-normalized for cosine similarity

### EmbeddingService

```python
class EmbeddingService:
    def __init__(self, model="text-embedding-3-small"):
        self._embeddings = LangChainEmbeddings(model=model, ...)
        self._async_embeddings = LangChainEmbeddings(model=model, ...)

    def embed_text(self, text: str) -> list[float]   # Sync single
    def embed_batch(self, texts: list[str]) -> list[list[float]]  # Sync batch
    async def aembed_text(self, text: str) -> list[float]  # Async single
    async def aembed_batch(self, texts: list[str]) -> list[list[float]]  # Async batch
```

### Retry Policy

All embedding calls use tenacity with exponential backoff:

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception),
)
```

### Normalization

Embeddings are L2-normalized before storage to ensure cosine distance (used in pgvector) produces correct cosine similarity:

```python
@staticmethod
def _normalize(vector: list[float]) -> list[float]:
    arr = np.array(vector, dtype=np.float64)
    norm = np.linalg.norm(arr)
    if norm == 0:
        return vector
    return (arr / norm).tolist()
```

---

## Retrieval Strategy

### Pure Vector Search

The `Retriever.retrieve()` method performs cosine distance search using pgvector's `<=>` operator:

```sql
SELECT document_chunks.*, documents.title, documents.source,
       document_chunks.embedding <=> :query_vec AS distance
FROM document_chunks
JOIN documents ON document_chunks.document_id = documents.id
ORDER BY document_chunks.embedding <=> :query_vec
LIMIT :k
```

- **Distance metric:** Cosine distance (`<=>`)
- **Score conversion:** `score = 1.0 - distance` (higher is better)
- **Filtering:** Optional `doc_type` filter for document type

### Hybrid Search (Vector + Keyword)

The `Retriever.hybrid_retrieve()` method combines vector similarity (70%) with PostgreSQL full-text search (30%):

```sql
SELECT document_chunks.*, documents.title, documents.source,
       (COALESCE(1.0 - (embedding <=> :query_vec), 0) * 0.7
        + COALESCE(ts_rank(to_tsvector('english', content), plainto_tsquery(:kw)), 0) * 0.3)
       AS combined_score
FROM document_chunks
JOIN documents ON document_chunks.document_id = documents.id
WHERE embedding <=> :query_vec < 0.8
   OR to_tsvector('english', content) @@ plainto_tsquery(:kw2)
ORDER BY combined_score DESC
LIMIT :k
```

**Weighting:**
- Vector similarity: 70%
- Keyword (full-text): 30%

**Prerequisites:**
- PostgreSQL `pg_trgm` extension enabled
- Full-text search configuration for English

---

## Query Processing

### Answer Generation

The `RagQA` class uses OpenAI's chat completions to generate answers from retrieved context.

#### Standard Answer

```python
qa = RagQA()
result = await qa.answer_question("What is the moving average crossover strategy?")
```

**System prompt:** Direct answers based on context; cites sources with `[Source N]`; acknowledges insufficient information.

**Response:**
```json
{
  "answer": "The moving average crossover strategy... [Source 1]",
  "sources": [
    {
      "title": "trading_strategy.txt",
      "source": "trading_strategy.txt",
      "score": 0.89,
      "content_snippet": "Moving average crossover strategy..."
    }
  ],
  "model": "gpt-4o-mini",
  "tokens_used": 342,
  "user_id": "user-uuid"
}
```

#### Answer with Structured Sources

```python
result = await qa.answer_with_sources("Explain options trading")
```

**System prompt:** Similar but explicitly requires inline citations and a dedicated "Sources" section at the end of the answer.

**Parameters:**
- Model: `gpt-4o-mini`
- Temperature: 0.3 (standard), 0.2 (with sources)
- Max tokens: 1024 (standard), 1536 (with sources)

### Context Assembly

The `Retriever.format_context()` static method assembles retrieved documents into a formatted string for the LLM prompt:

```
[Source 1] (Relevance: 0.89)
Title: trading_strategy.txt
Source: trading_strategy.txt
Content:
Moving average crossover strategy involves...

---
[Source 2] (Relevance: 0.72)
Title: options_guide.md
Source: options_guide.md
Content:
Options are financial derivatives...
```

---

## Knowledge Sources

### Uploaded Documents

Users upload documents via `POST /api/v1/documents/upload` which:
1. Stores the full document text in the `documents` table
2. Creates chunked records in `document_chunks` with vector embeddings
3. Documents are queryable via the RAG system

### Keyword Search Endpoint

`POST /api/v1/documents/search` provides a simpler keyword-matching search:

- Tokenizes query into words
- Scores chunks by word frequency normalized by chunk length
- Returns top-k results sorted by score
- Supports optional `doc_type` filter

### Future Knowledge Sources (Planned)

- **Market news articles** — Auto-ingested from news feeds
- **SEC filings** — Structured financial reports
- **Trading journals** — User's own trading notes
- **Strategy templates** — Pre-loaded strategy documentation
