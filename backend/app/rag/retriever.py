from typing import Optional

from loguru import logger
from sqlalchemy import select, text, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentChunk
from app.rag.embedding import EmbeddingService


class Retriever:
    def __init__(self, embedding_service: Optional[EmbeddingService] = None):
        self._embedding = embedding_service or EmbeddingService()

    async def retrieve(
        self,
        query: str,
        k: int = 5,
        doc_type: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> list[dict]:
        from app.core.dependencies import async_session_factory

        async with async_session_factory() as session:
            return await self._retrieve(session, query, k, doc_type)

    async def _retrieve(
        self,
        db: AsyncSession,
        query: str,
        k: int = 5,
        doc_type: Optional[str] = None,
    ) -> list[dict]:
        query_embedding = await self._embedding.aembed_text(query)
        embedding_str = f"[{','.join(str(v) for v in query_embedding)}]"

        stmt = (
            select(
                DocumentChunk,
                Document.title,
                Document.source,
                Document.doc_type,
                text("document_chunks.embedding <=> :query_vec").label("distance"),
            )
            .join(Document, DocumentChunk.document_id == Document.id)
            .order_by(text("document_chunks.embedding <=> :query_vec"))
            .limit(k)
            .params(query_vec=embedding_str)
        )

        if doc_type:
            stmt = stmt.where(Document.doc_type == doc_type)

        result = await db.execute(stmt)
        rows = result.all()

        documents = []
        for row in rows:
            chunk = row[0]
            documents.append({
                "id": str(chunk.id),
                "document_id": str(chunk.document_id),
                "document_title": row.title,
                "source": row.source,
                "doc_type": row.doc_type,
                "content": chunk.content,
                "chunk_index": chunk.chunk_index,
                "metadata": chunk.doc_metadata,
                "score": float(1.0 - row.distance) if row.distance is not None else 0.0,
            })

        return documents

    async def retrieve_with_scores(
        self,
        query: str,
        k: int = 5,
        db: Optional[AsyncSession] = None,
    ) -> list[tuple[dict, float]]:
        from app.core.dependencies import async_session_factory

        async with async_session_factory() as session:
            return await self._retrieve_with_scores(session, query, k)

    async def _retrieve_with_scores(
        self,
        db: AsyncSession,
        query: str,
        k: int = 5,
    ) -> list[tuple[dict, float]]:
        docs = await self._retrieve(db, query, k)
        return [(doc, doc.pop("score")) for doc in docs]

    async def hybrid_retrieve(
        self,
        query: str,
        k: int = 5,
        db: Optional[AsyncSession] = None,
    ) -> list[dict]:
        from app.core.dependencies import async_session_factory

        async with async_session_factory() as session:
            return await self._hybrid_retrieve(session, query, k)

    async def _hybrid_retrieve(
        self,
        db: AsyncSession,
        query: str,
        k: int = 5,
    ) -> list[dict]:
        query_embedding = await self._embedding.aembed_text(query)
        embedding_str = f"[{','.join(str(v) for v in query_embedding)}]"
        ts_query = func.plainto_tsquery("english", query)
        ts_vector = func.to_tsvector("english", DocumentChunk.content)

        vector_score = text("1.0 - (document_chunks.embedding <=> :query_vec)")
        keyword_score = text("ts_rank(:tsv, :tsq)").bindparams(
            tsv=ts_vector, tsq=ts_query
        )
        combined_score = text(
            "COALESCE(1.0 - (document_chunks.embedding <=> :query_vec2), 0) * 0.7 "
            "+ COALESCE(ts_rank(to_tsvector('english', document_chunks.content), plainto_tsquery('english', :kw)), 0) * 0.3"
        )

        stmt = (
            select(
                DocumentChunk,
                Document.title,
                Document.source,
                Document.doc_type,
                combined_score.label("combined_score"),
            )
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(
                or_(
                    text("embedding <=> :query_vec3 < 0.8"),
                    text("to_tsvector('english', document_chunks.content) @@ plainto_tsquery('english', :kw2)"),
                )
            )
            .order_by(text("combined_score DESC"))
            .limit(k)
            .params(
                query_vec=embedding_str,
                query_vec2=embedding_str,
                query_vec3=embedding_str,
                kw=query,
                kw2=query,
            )
        )

        result = await db.execute(stmt)
        rows = result.all()

        documents = []
        for row in rows:
            chunk = row[0]
            documents.append({
                "id": str(chunk.id),
                "document_id": str(chunk.document_id),
                "document_title": row.title,
                "source": row.source,
                "doc_type": row.doc_type,
                "content": chunk.content,
                "chunk_index": chunk.chunk_index,
                "metadata": chunk.doc_metadata,
                "score": float(row.combined_score) if row.combined_score is not None else 0.0,
            })

        return documents

    @staticmethod
    def format_context(documents: list[dict]) -> str:
        context_parts = []
        for i, doc in enumerate(documents, 1):
            title = doc.get("document_title", doc.get("title", "Untitled"))
            source = doc.get("source", "Unknown")
            content = doc.get("content", "")
            score = doc.get("score", 0.0)

            context_parts.append(
                f"[Source {i}] (Relevance: {score:.2f})\n"
                f"Title: {title}\n"
                f"Source: {source}\n"
                f"Content:\n{content}\n"
            )

        return "\n---\n".join(context_parts)
