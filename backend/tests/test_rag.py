import sys
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest


class TestEmbedText:
    def test_embed_returns_list_of_floats(self):
        with patch.dict("sys.modules", {"langchain_openai": MagicMock()}), \
             patch("app.rag.embedding.EmbeddingService._normalize", side_effect=lambda v: v):
            from app.rag.embedding import EmbeddingService
            service = EmbeddingService.__new__(EmbeddingService)
            service._dimension = 1536
            service._embeddings = MagicMock()
            service._embeddings.embed_query.return_value = [0.1, 0.2, 0.3]

            with patch.object(service, "_embeddings") as mock_emb:
                mock_emb.embed_query.return_value = [0.1, 0.2, 0.3]
                result = service.embed_text("test")
                assert isinstance(result, list)
                assert all(isinstance(v, float) for v in result)

    def test_embed_normalization(self):
        from app.rag.embedding import EmbeddingService
        vector = [3.0, 4.0]
        norm = np.linalg.norm(vector)
        result = EmbeddingService._normalize(vector)
        assert abs(result[0] - 3.0 / norm) < 1e-6
        assert abs(result[1] - 4.0 / norm) < 1e-6

    def test_embed_zero_vector_unchanged(self):
        from app.rag.embedding import EmbeddingService
        result = EmbeddingService._normalize([0.0, 0.0, 0.0])
        assert result == [0.0, 0.0, 0.0]


class TestChunkDocument:
    def test_chunk_splits_properly(self):
        from app.rag.ingestion import Ingestor
        ingestor = Ingestor()
        ingestor._embedding = MagicMock()
        text = " ".join(["word"] * 500)
        chunks = ingestor.chunk_document(text, chunk_size=100, overlap=20)
        assert len(chunks) > 1
        assert all(len(c) <= 100 for c in chunks)

    def test_chunk_with_overlap(self):
        from app.rag.ingestion import Ingestor
        ingestor = Ingestor()
        ingestor._embedding = MagicMock()
        text = " ".join([f"word{i}" for i in range(200)])
        chunks = ingestor.chunk_document(text, chunk_size=50, overlap=10)
        assert len(chunks) > 1
        assert all(c.strip() for c in chunks)

    def test_chunk_short_text(self):
        from app.rag.ingestion import Ingestor
        ingestor = Ingestor()
        ingestor._embedding = MagicMock()
        text = "Short document"
        chunks = ingestor.chunk_document(text, chunk_size=1000, overlap=200)
        assert len(chunks) == 1
        assert chunks[0] == "Short document"

    def test_chunk_empty_text(self):
        from app.rag.ingestion import Ingestor
        ingestor = Ingestor()
        ingestor._embedding = MagicMock()
        chunks = ingestor.chunk_document("", chunk_size=100, overlap=20)
        assert chunks == []


class TestRetrieve:
    def test_format_context(self):
        from app.rag.retriever import Retriever
        docs = [
            {
                "document_title": "Test Doc",
                "source": "test.pdf",
                "content": "This is test content about trading.",
                "score": 0.95,
            }
        ]
        context = Retriever.format_context(docs)
        assert "Test Doc" in context
        assert "test.pdf" in context
        assert "0.95" in context
        assert "[Source 1]" in context


class TestQAAnswer:
    def test_qa_answer_structure(self):
        from app.rag.qa import QA_SYSTEM_PROMPT, QA_WITH_SOURCES_SYSTEM_PROMPT
        assert "trading and financial assistant" in QA_SYSTEM_PROMPT
        assert "cite the source" in QA_WITH_SOURCES_SYSTEM_PROMPT
