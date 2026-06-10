import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import WebSocket, WebSocketDisconnect
from loguru import logger
from sqlalchemy import select, text

ConnectionId = int


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}
        self.user_connections: dict[str, list[WebSocket]] = {}
        self._connection_info: dict[ConnectionId, dict] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, session_id: str, user_id: str) -> None:
        await websocket.accept()
        async with self._lock:
            if session_id not in self.active_connections:
                self.active_connections[session_id] = []
            self.active_connections[session_id].append(websocket)

            if user_id not in self.user_connections:
                self.user_connections[user_id] = []
            self.user_connections[user_id].append(websocket)

            self._connection_info[id(websocket)] = {
                "user_id": user_id,
                "session_id": session_id,
                "connected_at": datetime.now(timezone.utc).isoformat(),
            }

        logger.info(
            f"WebSocket connected: session={session_id}, user={user_id}, "
            f"total_active={self.get_active_connections()}"
        )

    async def disconnect(self, websocket: WebSocket, session_id: str) -> None:
        async with self._lock:
            info = self._connection_info.pop(id(websocket), {})
            user_id = info.get("user_id")

            if session_id in self.active_connections:
                conns = self.active_connections[session_id]
                if websocket in conns:
                    conns.remove(websocket)
                if not conns:
                    del self.active_connections[session_id]

            if user_id and user_id in self.user_connections:
                conns = self.user_connections[user_id]
                if websocket in conns:
                    conns.remove(websocket)
                if not conns:
                    del self.user_connections[user_id]

        try:
            await websocket.close()
        except Exception:
            pass

        logger.info(
            f"WebSocket disconnected: session={session_id}, user={user_id or 'unknown'}, "
            f"total_active={self.get_active_connections()}"
        )

    async def send_personal_message(self, message: dict, session_id: str) -> None:
        async with self._lock:
            connections = self.active_connections.get(session_id, [])[:]

        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:
                pass

    async def broadcast(self, message: dict, session_id: str) -> None:
        async with self._lock:
            connections = self.active_connections.get(session_id, [])[:]

        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:
                pass

    async def send_to_user(self, message: dict, user_id: str) -> None:
        async with self._lock:
            connections = self.user_connections.get(user_id, [])[:]

        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:
                pass

    def get_active_connections(self) -> int:
        count = 0
        for conns in self.active_connections.values():
            count += len(conns)
        return count

    async def stream_chat(
        self, websocket: WebSocket, session_id: str, user_id: str
    ) -> None:
        await self.connect(websocket, session_id, user_id)

        keep_alive_task = asyncio.create_task(self._keep_alive(websocket))

        try:
            await websocket.send_json({"event": "connected", "session_id": session_id})

            while True:
                data = await websocket.receive_json()
                message = data.get("message", "")
                if not message:
                    await websocket.send_json({"event": "error", "detail": "Empty message"})
                    continue

                from app.core.dependencies import async_session_factory
                from app.models.chat import ChatHistory, ChatRole

                async with async_session_factory() as db:
                    user_msg = ChatHistory(
                        user_id=uuid.UUID(user_id) if user_id else uuid.uuid4(),
                        session_id=session_id,
                        role=ChatRole.USER,
                        content=message,
                    )
                    db.add(user_msg)
                    await db.flush()

                try:
                    from app.agents.orchestrator import AgentOrchestrator
                    orchestrator = AgentOrchestrator()
                except Exception:
                    from app.rag.qa import RagQA
                    qa = RagQA()
                    answer_data = await qa.answer_question(message, user_id=user_id)
                    full_response = answer_data.get("answer", "")

                    for i in range(0, len(full_response), 50):
                        chunk = full_response[i:i + 50]
                        await websocket.send_json({"event": "chunk", "content": chunk})
                        await asyncio.sleep(0.02)

                    async with async_session_factory() as db:
                        assistant_msg = ChatHistory(
                            user_id=uuid.UUID(user_id) if user_id else uuid.uuid4(),
                            session_id=session_id,
                            role=ChatRole.ASSISTANT,
                            content=full_response,
                            metadata={"sources": answer_data.get("sources", [])},
                        )
                        db.add(assistant_msg)

                    await websocket.send_json({
                        "event": "done",
                        "session_id": session_id,
                        "sources": answer_data.get("sources", []),
                    })
                    continue

                full_response = ""
                async for chunk in orchestrator.process_message_stream(
                    message=message,
                    user_id=user_id,
                    session_id=session_id,
                ):
                    full_response += chunk
                    await websocket.send_json({"event": "chunk", "content": chunk})

                async with async_session_factory() as db:
                    assistant_msg = ChatHistory(
                        user_id=uuid.UUID(user_id) if user_id else uuid.uuid4(),
                        session_id=session_id,
                        role=ChatRole.ASSISTANT,
                        content=full_response,
                    )
                    db.add(assistant_msg)

                await websocket.send_json({"event": "done", "session_id": session_id})

        except WebSocketDisconnect:
            logger.info(f"Chat WebSocket disconnected: session={session_id}")
        except Exception as e:
            logger.error(f"Chat streaming error: {e}")
            try:
                await websocket.send_json({"event": "error", "detail": str(e)})
            except Exception:
                pass
        finally:
            keep_alive_task.cancel()
            try:
                await keep_alive_task
            except asyncio.CancelledError:
                pass
            await self.disconnect(websocket, session_id)

    async def stream_market_data(
        self, websocket: WebSocket, symbols: list[str]
    ) -> None:
        await websocket.accept()

        keep_alive_task = asyncio.create_task(self._keep_alive(websocket))

        try:
            await websocket.send_json({
                "event": "subscribed",
                "symbols": symbols,
            })

            from app.services.upstox import UpstoxClient
            client = UpstoxClient()

            while True:
                for symbol in symbols:
                    try:
                        quote = await client.get_quote(symbol)
                        await websocket.send_json({
                            "event": "market_data",
                            "symbol": symbol,
                            "data": quote,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        })
                    except Exception as e:
                        logger.warning(f"Failed to fetch {symbol}: {e}")

                await asyncio.sleep(5)

        except WebSocketDisconnect:
            logger.info(f"Market data WebSocket disconnected for {symbols}")
        except Exception as e:
            logger.error(f"Market data streaming error: {e}")
        finally:
            keep_alive_task.cancel()
            try:
                await keep_alive_task
            except asyncio.CancelledError:
                pass
            try:
                await websocket.close()
            except Exception:
                pass

    async def stream_alerts(
        self, websocket: WebSocket, user_id: str
    ) -> None:
        await websocket.accept()

        keep_alive_task = asyncio.create_task(self._keep_alive(websocket))
        last_check = datetime.now(timezone.utc)

        try:
            await websocket.send_json({"event": "alerts_connected", "user_id": user_id})

            from app.core.dependencies import async_session_factory
            from app.models.alert import Alert

            while True:
                async with async_session_factory() as db:
                    result = await db.execute(
                        select(Alert)
                        .where(
                            Alert.user_id == uuid.UUID(user_id),
                            Alert.created_at > last_check,
                            Alert.triggered_at.isnot(None),
                        )
                        .order_by(Alert.created_at.desc())
                    )
                    alerts = result.scalars().all()

                    for alert in alerts:
                        await websocket.send_json({
                            "event": "alert",
                            "data": {
                                "id": str(alert.id),
                                "symbol": alert.symbol,
                                "alert_type": alert.alert_type.value,
                                "condition": alert.condition.value,
                                "value": alert.value,
                                "is_active": alert.is_active,
                                "triggered_at": alert.triggered_at.isoformat() if alert.triggered_at else None,
                                "created_at": alert.created_at.isoformat() if alert.created_at else None,
                            },
                        })

                    if alerts:
                        last_check = alerts[0].created_at or datetime.now(timezone.utc)

                await asyncio.sleep(5)

        except WebSocketDisconnect:
            logger.info(f"Alert WebSocket disconnected for user={user_id}")
        except Exception as e:
            logger.error(f"Alert streaming error: {e}")
        finally:
            keep_alive_task.cancel()
            try:
                await keep_alive_task
            except asyncio.CancelledError:
                pass
            try:
                await websocket.close()
            except Exception:
                pass

    async def stream_portfolio_updates(
        self, websocket: WebSocket, user_id: str
    ) -> None:
        await websocket.accept()

        keep_alive_task = asyncio.create_task(self._keep_alive(websocket))
        last_check = datetime.now(timezone.utc)

        try:
            await websocket.send_json({
                "event": "portfolio_connected",
                "user_id": user_id,
            })

            from app.core.dependencies import async_session_factory
            from app.models.portfolio import Portfolio, Position, Trade

            while True:
                async with async_session_factory() as db:
                    portfolio_result = await db.execute(
                        select(Portfolio).where(Portfolio.user_id == uuid.UUID(user_id))
                    )
                    portfolio = portfolio_result.scalar_one_or_none()

                    if portfolio:
                        if portfolio.updated_at and portfolio.updated_at > last_check:
                            await websocket.send_json({
                                "event": "portfolio_update",
                                "data": {
                                    "id": str(portfolio.id),
                                    "current_value": float(portfolio.current_value or 0),
                                    "total_invested": float(portfolio.total_invested or 0),
                                    "pnl": float(portfolio.pnl or 0),
                                    "updated_at": portfolio.updated_at.isoformat() if portfolio.updated_at else None,
                                },
                            })

                        positions_result = await db.execute(
                            select(Position).where(
                                Position.portfolio_id == portfolio.id,
                                Position.updated_at > last_check,
                            )
                        )
                        positions = positions_result.scalars().all()

                        for pos in positions:
                            await websocket.send_json({
                                "event": "position_update",
                                "data": {
                                    "id": str(pos.id),
                                    "symbol": pos.symbol,
                                    "quantity": float(pos.quantity or 0),
                                    "avg_price": float(pos.avg_price or 0),
                                    "current_price": float(pos.current_price or 0),
                                    "pnl": float(pos.pnl or 0),
                                    "updated_at": pos.updated_at.isoformat() if pos.updated_at else None,
                                },
                            })

                        trades_result = await db.execute(
                            select(Trade).where(
                                Trade.portfolio_id == portfolio.id,
                                Trade.created_at > last_check,
                            )
                            .order_by(Trade.created_at.desc())
                            .limit(10)
                        )
                        trades = trades_result.scalars().all()

                        for trade in trades:
                            await websocket.send_json({
                                "event": "trade_update",
                                "data": {
                                    "id": str(trade.id),
                                    "symbol": trade.symbol,
                                    "trade_type": trade.trade_type.value if trade.trade_type else "buy",
                                    "quantity": float(trade.quantity or 0),
                                    "price": float(trade.price or 0),
                                    "total": float(trade.total or 0),
                                    "trade_date": trade.trade_date.isoformat() if trade.trade_date else None,
                                    "created_at": trade.created_at.isoformat() if trade.created_at else None,
                                },
                            })

                        if positions or trades:
                            last_check = datetime.now(timezone.utc)

                await asyncio.sleep(5)

        except WebSocketDisconnect:
            logger.info(f"Portfolio WebSocket disconnected for user={user_id}")
        except Exception as e:
            logger.error(f"Portfolio streaming error: {e}")
        finally:
            keep_alive_task.cancel()
            try:
                await keep_alive_task
            except asyncio.CancelledError:
                pass
            try:
                await websocket.close()
            except Exception:
                pass

    @staticmethod
    async def _keep_alive(websocket: WebSocket) -> None:
        try:
            while True:
                await asyncio.sleep(30)
                try:
                    await websocket.send_json({"event": "ping", "timestamp": datetime.now(timezone.utc).isoformat()})
                except Exception:
                    break
        except asyncio.CancelledError:
            pass
