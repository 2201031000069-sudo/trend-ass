from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class DocumentCreate(BaseModel):
    title: str
    source: str | None = None
    doc_type: str | None = None
    content: str
    metadata: dict | None = None


class DocumentChunkResponse(BaseModel):
    id: UUID
    chunk_index: int
    content: str
    metadata: dict | None = None

    model_config = {"from_attributes": True}


class DocumentResponse(BaseModel):
    id: UUID
    title: str
    source: str | None = None
    doc_type: str | None = None
    content: str
    metadata: dict | None = None
    created_at: datetime
    chunks: list[DocumentChunkResponse] = []

    model_config = {"from_attributes": True}


class DocumentSearchRequest(BaseModel):
    query: str
    top_k: int = 5
    doc_type: str | None = None


class DocumentSearchResponse(BaseModel):
    results: list[dict]
