import uuid
from pathlib import Path
from typing import Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter
from loguru import logger
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentChunk
from app.rag.embedding import EmbeddingService

SENTINEL_TOKEN = "<|sentinel|>"
CHUNK_SEPARATORS = ["\n\n", "\n", ".", " ", ""]


class Ingestor:
    def __init__(self, embedding_service: Optional[EmbeddingService] = None):
        self._embedding = embedding_service or EmbeddingService()

    def chunk_document(
        self, text: str, chunk_size: int = 1000, overlap: int = 200
    ) -> list[str]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            separators=CHUNK_SEPARATORS,
            length_function=len,
        )
        chunks = splitter.split_text(text)
        return [c.strip() for c in chunks if c.strip()]

    async def ingest_document(
        self,
        title: str,
        content: str,
        source: str,
        doc_type: str,
        metadata: Optional[dict] = None,
        db: Optional[AsyncSession] = None,
    ) -> Document:
        from app.core.dependencies import async_session_factory

        if db is None:
            async with async_session_factory() as session:
                return await self._ingest_document(
                    session, title, content, source, doc_type, metadata
                )
        return await self._ingest_document(
            db, title, content, source, doc_type, metadata
        )

    async def _ingest_document(
        self,
        db: AsyncSession,
        title: str,
        content: str,
        source: str,
        doc_type: str,
        metadata: Optional[dict] = None,
    ) -> Document:
        chunks = self.chunk_document(content)

        doc = Document(
            title=title,
            content=content,
            source=source,
            doc_type=doc_type,
            doc_metadata=metadata or {},
        )
        db.add(doc)
        await db.flush()

        chunk_texts = []
        for idx, chunk_content in enumerate(chunks):
            chunk = DocumentChunk(
                document_id=doc.id,
                chunk_index=idx,
                content=chunk_content,
                doc_metadata=metadata or {},
            )
            db.add(chunk)
            chunk_texts.append(chunk_content)

        embeddings = await self._embedding.aembed_batch(chunk_texts)

        result = await db.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == doc.id)
            .order_by(DocumentChunk.chunk_index)
        )
        db_chunks = list(result.scalars().all())

        for chunk, embedding in zip(db_chunks, embeddings):
            chunk.embedding = embedding

        await db.flush()
        await db.refresh(doc, ["chunks"])
        logger.info(f"Ingested document '{title}' with {len(chunks)} chunks")
        return doc

    async def ingest_from_file(
        self, file_path: str, db: Optional[AsyncSession] = None
    ) -> Document:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        suffix = path.suffix.lower()
        if suffix not in {".txt", ".md"}:
            raise ValueError(f"Unsupported file format: {suffix}")

        content = path.read_text(encoding="utf-8", errors="replace")
        doc_type = suffix.lstrip(".")

        return await self.ingest_document(
            title=path.stem,
            content=content,
            source=str(path),
            doc_type=doc_type,
            doc_metadata={"file_name": path.name, "file_size": path.stat().st_size},
            db=db,
        )

    async def delete_document(
        self, document_id: str, db: Optional[AsyncSession] = None
    ) -> None:
        from app.core.dependencies import async_session_factory

        if db is None:
            async with async_session_factory() as session:
                await self._delete_document(session, document_id)
        else:
            await self._delete_document(db, document_id)

    async def _delete_document(
        self, db: AsyncSession, document_id: str
    ) -> None:
        doc_uuid = uuid.UUID(document_id) if isinstance(document_id, str) else document_id
        result = await db.execute(select(Document).where(Document.id == doc_uuid))
        doc = result.scalar_one_or_none()
        if not doc:
            logger.warning(f"Document {document_id} not found for deletion")
            return

        await db.execute(
            text("DELETE FROM document_chunks WHERE document_id = :doc_id"),
            {"doc_id": doc_uuid},
        )
        await db.delete(doc)
        await db.flush()
        logger.info(f"Deleted document {document_id}")
