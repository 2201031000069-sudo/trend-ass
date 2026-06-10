from datetime import datetime

from pydantic import BaseModel


class AgentRequest(BaseModel):
    session_id: str
    message: str
    context: dict | None = None
    stream: bool = True


class AgentResponse(BaseModel):
    session_id: str
    message: str
    agent_name: str | None = None
    tokens_used: int | None = None
    duration_ms: float | None = None
    data: dict | None = None


class AgentStatus(BaseModel):
    agent_name: str
    status: str
    is_processing: bool
    last_active: datetime | None = None
