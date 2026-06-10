import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_db
from app.core.security import get_current_active_user
from app.models.document import Document, DocumentChunk
from app.schemas.document import (
    DocumentResponse,
    DocumentSearchRequest,
    DocumentSearchResponse,
    DocumentCreate,
)

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".csv", ".json", ".html"}


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Document:
    file_ext = Path(file.filename or "").suffix.lower()
    if file_ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file_ext}. Supported: {', '.join(SUPPORTED_EXTENSIONS)}",
        )

    content_bytes = await file.read()
    content = content_bytes.decode("utf-8", errors="replace")

    doc = Document(
        title=file.filename or "untitled",
        content=content,
        source=file.filename,
        doc_type=file_ext.lstrip("."),
        doc_metadata={"user_id": str(current_user["id"]), "size_bytes": len(content_bytes)},
    )
    db.add(doc)
    await db.flush()

    chunks = _chunk_text(content, doc.id)
    for idx, chunk_content in enumerate(chunks):
        chunk = DocumentChunk(
            document_id=doc.id,
            chunk_index=idx,
            content=chunk_content,
            doc_metadata={"source": file.filename},
        )
        db.add(chunk)

    await db.refresh(doc, ["chunks"])
    return doc


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[Document]:
    result = await db.execute(
        select(Document).order_by(Document.created_at.desc())
    )
    return list(result.scalars().all())


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> None:
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    await db.execute(
        text("DELETE FROM document_chunks WHERE document_id = :doc_id"),
        {"doc_id": document_id},
    )
    await db.delete(doc)


@router.post("/search", response_model=DocumentSearchResponse)
async def search_documents(
    payload: DocumentSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> DocumentSearchResponse:
    query = select(DocumentChunk)

    if payload.doc_type:
        query = query.join(Document).where(Document.doc_type == payload.doc_type)

    query = query.order_by(DocumentChunk.chunk_index).limit(payload.top_k)
    result = await db.execute(query)
    chunks = result.scalars().all()

    search_term = payload.query.lower()
    scored_chunks = []
    for chunk in chunks:
        content_lower = chunk.content.lower()
        score = content_lower.count(search_term)
        if score > 0 or search_term in content_lower[:100]:
            scored_chunks.append({
                "id": str(chunk.id),
                "document_id": str(chunk.document_id),
                "content": chunk.content[:500],
                "score": score / max(len(chunk.content), 1) * 100,
                "metadata": chunk.doc_metadata,
            })

    scored_chunks.sort(key=lambda x: x["score"], reverse=True)

    return DocumentSearchResponse(results=scored_chunks[:payload.top_k])


def _chunk_text(text: str, doc_id: uuid.UUID, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        if chunk.strip():
            chunks.append(chunk)
        if end >= len(words):
            break
        start = end - overlap

    return chunks
