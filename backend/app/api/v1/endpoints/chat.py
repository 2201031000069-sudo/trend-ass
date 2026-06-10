import json
import uuid
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.core.dependencies import get_agent_orchestrator, get_db
from app.core.security import get_current_active_user
from app.models.chat import ChatHistory, ChatRole
from app.schemas.chat import (
    ChatHistoryResponse,
    ChatMessageResponse,
    ChatRequest,
    ChatResponse,
    SessionCreate,
    SessionResponse,
)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    payload: SessionCreate,
    current_user: dict = Depends(get_current_active_user),
) -> SessionResponse:
    session_id = payload.session_id or str(uuid.uuid4())
    return SessionResponse(session_id=session_id, created_at=None)


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[SessionResponse]:
    result = await db.execute(
        select(ChatHistory.session_id)
        .where(ChatHistory.user_id == current_user["id"])
        .distinct()
        .order_by(ChatHistory.session_id)
    )
    session_ids = result.scalars().all()
    return [SessionResponse(session_id=sid, created_at=None) for sid in session_ids]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> None:
    await db.execute(
        delete(ChatHistory).where(
            ChatHistory.session_id == session_id,
            ChatHistory.user_id == current_user["id"],
        )
    )


@router.get("/sessions/{session_id}/messages", response_model=ChatHistoryResponse)
async def get_session_messages(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ChatHistoryResponse:
    result = await db.execute(
        select(ChatHistory)
        .where(
            ChatHistory.session_id == session_id,
            ChatHistory.user_id == current_user["id"],
        )
        .order_by(ChatHistory.created_at.asc())
    )
    messages = result.scalars().all()
    return ChatHistoryResponse(
        messages=[
            ChatMessageResponse(
                id=msg.id,
                role=msg.role.value,
                content=msg.content,
                created_at=msg.created_at,
            )
            for msg in messages
        ]
    )


@router.post("/send", response_model=ChatResponse)
async def send_message(
    payload: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
    orchestrator=Depends(get_agent_orchestrator),
) -> ChatResponse:
    user_msg = ChatHistory(
        user_id=current_user["id"],
        session_id=payload.session_id,
        role=ChatRole.USER,
        content=payload.message,
    )
    db.add(user_msg)

    agent_response = await orchestrator.process_message(
        message=payload.message,
        user_id=current_user["id"],
        session_id=payload.session_id,
    )

    assistant_msg = ChatHistory(
        user_id=current_user["id"],
        session_id=payload.session_id,
        role=ChatRole.ASSISTANT,
        content=agent_response.get("response", ""),
        tokens_used=0,
        metadata=agent_response.get("data"),
    )
    db.add(assistant_msg)

    return ChatResponse(
        message=agent_response.get("response", ""),
        session_id=payload.session_id,
        tokens_used=0,
    )


@router.post("/stream")
async def stream_chat(
    payload: ChatRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
    orchestrator=Depends(get_agent_orchestrator),
) -> EventSourceResponse:
    user_msg = ChatHistory(
        user_id=current_user["id"],
        session_id=payload.session_id,
        role=ChatRole.USER,
        content=payload.message,
    )
    db.add(user_msg)

    async def event_generator() -> AsyncGenerator[dict, None]:
        full_response = ""
        async for chunk in orchestrator.process_message_stream(
            message=payload.message,
            user_id=current_user["id"],
            session_id=payload.session_id,
        ):
            if await request.is_disconnected():
                break
            full_response += chunk
            yield {"event": "chunk", "data": json.dumps({"content": chunk})}

        assistant_msg = ChatHistory(
            user_id=current_user["id"],
            session_id=payload.session_id,
            role=ChatRole.ASSISTANT,
            content=full_response,
        )
        db.add(assistant_msg)

        yield {"event": "done", "data": json.dumps({"session_id": payload.session_id})}

    return EventSourceResponse(event_generator())


@router.websocket("/ws/{session_id}")
async def chat_websocket(
    websocket: WebSocket,
    session_id: str,
    db: AsyncSession = Depends(get_db),
    orchestrator=Depends(get_agent_orchestrator),
):
    await websocket.accept()

    try:
        auth_data = await websocket.receive_json()
        token = auth_data.get("token")
        if not token:
            await websocket.send_json({"error": "Missing token"})
            await websocket.close(code=1008)
            return

        from app.core.security import decode_token
        try:
            token_data = decode_token(token)
        except HTTPException:
            await websocket.send_json({"error": "Invalid token"})
            await websocket.close(code=1008)
            return

        user_id = token_data.get("sub")
        if not user_id:
            await websocket.send_json({"error": "Invalid token payload"})
            await websocket.close(code=1008)
            return

        await websocket.send_json({"event": "connected", "session_id": session_id})

        while True:
            data = await websocket.receive_json()
            message = data.get("message")
            if not message:
                await websocket.send_json({"error": "Empty message"})
                continue

            user_msg = ChatHistory(
                user_id=user_id,
                session_id=session_id,
                role=ChatRole.USER,
                content=message,
            )
            db.add(user_msg)

            full_response = ""
            async for chunk in orchestrator.process_message_stream(
                message=message,
                user_id=user_id,
                session_id=session_id,
            ):
                full_response += chunk
                await websocket.send_json({"event": "chunk", "content": chunk})

            assistant_msg = ChatHistory(
                user_id=user_id,
                session_id=session_id,
                role=ChatRole.ASSISTANT,
                content=full_response,
            )
            db.add(assistant_msg)

            await websocket.send_json({"event": "done", "session_id": session_id})

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json({"event": "error", "detail": str(e)})
        except Exception:
            pass
