from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    session_id: str
    stream: bool = True


class ChatResponse(BaseModel):
    message: str
    session_id: str
    role: str = "assistant"
    tokens_used: int | None = None


class ChatMessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatHistoryResponse(BaseModel):
    messages: list[ChatMessageResponse]


class SessionCreate(BaseModel):
    session_id: str | None = None


class SessionResponse(BaseModel):
    session_id: str
    created_at: datetime
