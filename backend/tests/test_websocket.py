import json
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import WebSocket, WebSocketDisconnect

from app.websocket.manager import ConnectionManager


class TestWebSocketConnect:
    @pytest.mark.asyncio
    async def test_connect_establishes_connection(self):
        manager = ConnectionManager()
        mock_ws = AsyncMock(spec=WebSocket)
        session_id = str(uuid4())
        user_id = str(uuid4())

        await manager.connect(mock_ws, session_id, user_id)

        assert session_id in manager.active_connections
        assert user_id in manager.user_connections
        assert len(manager.active_connections[session_id]) == 1
        assert len(manager.user_connections[user_id]) == 1
        mock_ws.accept.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_connect_multiple_same_session(self):
        manager = ConnectionManager()
        ws1 = AsyncMock(spec=WebSocket)
        ws2 = AsyncMock(spec=WebSocket)
        session_id = str(uuid4())
        user_id = str(uuid4())

        await manager.connect(ws1, session_id, user_id)
        await manager.connect(ws2, session_id, user_id)

        assert len(manager.active_connections[session_id]) == 2


class TestWebSocketDisconnect:
    @pytest.mark.asyncio
    async def test_disconnect_cleans_up(self):
        manager = ConnectionManager()
        mock_ws = AsyncMock(spec=WebSocket)
        session_id = str(uuid4())
        user_id = str(uuid4())

        await manager.connect(mock_ws, session_id, user_id)
        await manager.disconnect(mock_ws, session_id)

        assert session_id not in manager.active_connections
        assert user_id not in manager.user_connections
        mock_ws.close.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_disconnect_unknown_session_does_nothing(self):
        manager = ConnectionManager()
        mock_ws = AsyncMock(spec=WebSocket)

        await manager.disconnect(mock_ws, str(uuid4()))
        assert mock_ws.close.called


class TestSendMessage:
    @pytest.mark.asyncio
    async def test_send_personal_message(self):
        manager = ConnectionManager()
        mock_ws = AsyncMock(spec=WebSocket)
        session_id = str(uuid4())
        user_id = str(uuid4())

        await manager.connect(mock_ws, session_id, user_id)

        message = {"event": "chat", "content": "Hello"}
        await manager.send_personal_message(message, session_id)

        mock_ws.send_json.assert_awaited_once_with(message)

    @pytest.mark.asyncio
    async def test_send_to_nonexistent_session(self):
        manager = ConnectionManager()
        await manager.send_personal_message(
            {"event": "test"}, str(uuid4())
        )


class TestBroadcast:
    @pytest.mark.asyncio
    async def test_broadcast_reaches_all_connections(self):
        manager = ConnectionManager()
        ws1 = AsyncMock(spec=WebSocket)
        ws2 = AsyncMock(spec=WebSocket)
        ws3 = AsyncMock(spec=WebSocket)
        session_id = str(uuid4())
        user_id = str(uuid4())

        await manager.connect(ws1, session_id, user_id)
        await manager.connect(ws2, session_id, user_id)

        other_session = str(uuid4())
        await manager.connect(ws3, other_session, str(uuid4()))

        message = {"event": "broadcast", "data": "market_update"}
        await manager.broadcast(message, session_id)

        ws1.send_json.assert_awaited_once_with(message)
        ws2.send_json.assert_awaited_once_with(message)
        ws3.send_json.assert_not_called()

    @pytest.mark.asyncio
    async def test_broadcast_with_failing_connection(self):
        manager = ConnectionManager()
        ws1 = AsyncMock(spec=WebSocket)
        ws1.send_json.side_effect = Exception("Connection lost")
        ws2 = AsyncMock(spec=WebSocket)
        session_id = str(uuid4())

        await manager.connect(ws1, session_id, str(uuid4()))
        await manager.connect(ws2, session_id, str(uuid4()))

        await manager.broadcast({"event": "test"}, session_id)
        ws2.send_json.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_active_connections_count(self):
        manager = ConnectionManager()
        ws1 = AsyncMock(spec=WebSocket)
        ws2 = AsyncMock(spec=WebSocket)

        assert manager.get_active_connections() == 0

        await manager.connect(ws1, str(uuid4()), str(uuid4()))
        assert manager.get_active_connections() == 1

        await manager.connect(ws2, str(uuid4()), str(uuid4()))
        assert manager.get_active_connections() == 2
