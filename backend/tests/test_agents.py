from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.agents.state import SupervisorDecision
from app.agents.supervisor import supervisor_node


class TestSupervisorDecision:
    @pytest.mark.asyncio
    async def test_supervisor_decision_market(self):
        state = {
            "messages": [{"role": "user", "content": "What is NIFTY price?"}],
            "current_agent": None,
            "session_id": str(uuid4()),
            "user_id": str(uuid4()),
            "context": {},
            "agent_outputs": {},
            "final_response": None,
            "technical_summary": None,
            "key_levels": None,
            "trend_direction": None,
            "indicators": None,
            "news_summary": None,
            "sentiment_score": None,
            "key_events": None,
            "risk_assessment": None,
            "suggested_position_size": None,
            "stop_loss": None,
            "risk_reward_ratio": None,
            "portfolio_summary": None,
            "performance": None,
            "recommendations": None,
            "context_memories": None,
            "user_preferences": None,
            "triggered_alerts": None,
            "alert_recommendations": None,
            "iteration_count": 0,
        }
        with patch("app.agents.supervisor.ChatOpenAI") as mock_chat:
            instance = mock_chat.return_value
            structured = instance.with_structured_output.return_value
            structured.invoke.return_value = SupervisorDecision(
                next_agent="market_agent",
                reasoning="User is asking about a stock price, routing to market_agent.",
            )
            result = supervisor_node(state)
            assert result["current_agent"] == "market_agent"

    @pytest.mark.asyncio
    async def test_supervisor_decision_technical(self):
        state = {
            "messages": [{"role": "user", "content": "RSI of Reliance"}],
            "current_agent": None,
            "session_id": str(uuid4()),
            "user_id": str(uuid4()),
            "context": {},
            "agent_outputs": {},
            "final_response": None,
            "technical_summary": None,
            "key_levels": None,
            "trend_direction": None,
            "indicators": None,
            "news_summary": None,
            "sentiment_score": None,
            "key_events": None,
            "risk_assessment": None,
            "suggested_position_size": None,
            "stop_loss": None,
            "risk_reward_ratio": None,
            "portfolio_summary": None,
            "performance": None,
            "recommendations": None,
            "context_memories": None,
            "user_preferences": None,
            "triggered_alerts": None,
            "alert_recommendations": None,
            "iteration_count": 0,
        }
        with patch("app.agents.supervisor.ChatOpenAI") as mock_chat:
            instance = mock_chat.return_value
            structured = instance.with_structured_output.return_value
            structured.invoke.return_value = SupervisorDecision(
                next_agent="technical_analysis_agent",
                reasoning="User is asking about RSI, routing to technical analysis agent.",
            )
            result = supervisor_node(state)
            assert result["current_agent"] == "technical_analysis_agent"

    @pytest.mark.asyncio
    async def test_supervisor_decision_risk(self):
        state = {
            "messages": [{"role": "user", "content": "Position size for 10000 capital"}],
            "current_agent": None,
            "session_id": str(uuid4()),
            "user_id": str(uuid4()),
            "context": {},
            "agent_outputs": {},
            "final_response": None,
            "technical_summary": None,
            "key_levels": None,
            "trend_direction": None,
            "indicators": None,
            "news_summary": None,
            "sentiment_score": None,
            "key_events": None,
            "risk_assessment": None,
            "suggested_position_size": None,
            "stop_loss": None,
            "risk_reward_ratio": None,
            "portfolio_summary": None,
            "performance": None,
            "recommendations": None,
            "context_memories": None,
            "user_preferences": None,
            "triggered_alerts": None,
            "alert_recommendations": None,
            "iteration_count": 0,
        }
        with patch("app.agents.supervisor.ChatOpenAI") as mock_chat:
            instance = mock_chat.return_value
            structured = instance.with_structured_output.return_value
            structured.invoke.return_value = SupervisorDecision(
                next_agent="risk_agent",
                reasoning="User is asking about position sizing, routing to risk agent.",
            )
            result = supervisor_node(state)
            assert result["current_agent"] == "risk_agent"


class TestMarketAgentTools:
    def test_get_stock_quote_tool_name(self):
        from app.agents.tools import get_stock_quote
        assert get_stock_quote.name == "get_stock_quote"
        assert "stock quote" in get_stock_quote.description.lower()

    def test_market_tools_defined(self):
        from app.agents.tools import market_tools
        assert len(market_tools) >= 3
        names = [t.name for t in market_tools]
        assert "get_stock_quote" in names
        assert "get_historical_candles" in names
        assert "search_symbols" in names


class TestTechnicalAgentTools:
    def test_calculate_rsi_tool(self):
        from app.agents.tools import calculate_rsi
        assert calculate_rsi.name == "calculate_rsi"
        assert "RSI" in calculate_rsi.description.upper()

    def test_technical_tools_defined(self):
        from app.agents.tools import technical_tools
        assert len(technical_tools) >= 3
        names = [t.name for t in technical_tools]
        assert "calculate_rsi" in names
        assert "calculate_macd" in names
        assert "get_technical_analysis" in names


class TestRiskAgentTools:
    def test_calculate_position_size_tool(self):
        from app.agents.tools import calculate_position_size
        assert calculate_position_size.name == "calculate_position_size"

    def test_calculate_risk_reward_tool(self):
        from app.agents.tools import calculate_risk_reward
        assert calculate_risk_reward.name == "calculate_risk_reward"

    def test_risk_tools_defined(self):
        from app.agents.tools import risk_tools
        assert len(risk_tools) >= 2


class TestOrchestrator:
    @pytest.mark.asyncio
    async def test_route_query(self):
        with patch("app.agents.orchestrator.ChatOpenAI") as mock_chat:
            llm_instance = mock_chat.return_value
            structured = llm_instance.with_structured_output.return_value
            structured.invoke.return_value = SupervisorDecision(
                next_agent="technical_analysis_agent",
                reasoning="Technical analysis needed",
            )

            with patch("app.agents.orchestrator.StateGraph") as mock_graph:
                mock_graph_instance = mock_graph.return_value
                mock_compiled = MagicMock()
                mock_graph_instance.compile.return_value = mock_compiled

                from app.agents.orchestrator import AgentOrchestrator
                orchestrator = AgentOrchestrator(redis_client=None)
                decision = await orchestrator.route_query(
                    query="Analyze RSI of TCS",
                    user_id=str(uuid4()),
                )
                assert decision == "technical_analysis_agent"

    @pytest.mark.asyncio
    async def test_process_message(self):
        with patch("app.agents.orchestrator.ChatOpenAI") as mock_chat:
            llm_instance = mock_chat.return_value
            structured = llm_instance.with_structured_output.return_value
            structured.invoke.return_value = SupervisorDecision(
                next_agent="market_agent",
                reasoning="Routing to market agent",
            )

            with patch("app.agents.orchestrator.StateGraph") as mock_graph:
                mock_graph_instance = mock_graph.return_value
                mock_compiled = MagicMock()
                mock_graph_instance.compile.return_value = mock_compiled

                from app.agents.orchestrator import AgentOrchestrator
                orchestrator = AgentOrchestrator(redis_client=None)
                orchestrator.market_graph = AsyncMock()
                orchestrator.market_graph.ainvoke.return_value = {
                    "final_response": "NIFTY is trading at 22350.75",
                    "agent_outputs": {
                        "market_agent": {
                            "response": "NIFTY is trading at 22350.75, up 0.56%",
                        }
                    },
                }

                result = await orchestrator.process_message(
                    message="What is NIFTY price?",
                    user_id=str(uuid4()),
                    session_id=str(uuid4()),
                )
                assert "session_id" in result
                assert "response" in result
                assert "agents_used" in result
                assert "NIFTY" in result["response"]

    @pytest.mark.asyncio
    async def test_process_message_with_redis(self):
        with patch("app.agents.orchestrator.ChatOpenAI") as mock_chat:
            llm_instance = mock_chat.return_value
            structured = llm_instance.with_structured_output.return_value
            structured.invoke.return_value = SupervisorDecision(
                next_agent="FINISH",
                reasoning="Simple greeting",
            )

            with patch("app.agents.orchestrator.StateGraph") as mock_graph:
                mock_graph_instance = mock_graph.return_value
                mock_compiled = MagicMock()
                mock_graph_instance.compile.return_value = mock_compiled

                from app.agents.orchestrator import AgentOrchestrator
                mock_redis = AsyncMock()
                mock_redis.get.return_value = None
                mock_redis.setex.return_value = True

                orchestrator = AgentOrchestrator(redis_client=mock_redis)
                orchestrator.market_graph = AsyncMock()
                orchestrator.market_graph.ainvoke.return_value = {
                    "final_response": "Hello! How can I help you today?",
                    "agent_outputs": {},
                }

                result = await orchestrator.process_message(
                    message="Hello",
                    user_id=str(uuid4()),
                    session_id=str(uuid4()),
                )
                assert result["response"]
                mock_redis.get.assert_awaited()
