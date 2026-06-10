import json
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from typing import Any

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from redis.asyncio import Redis

from app.agents.state import AgentState
from app.agents.supervisor import supervisor_node
from app.agents.market_agent import market_agent_node
from app.agents.technical_agent import technical_agent_node
from app.agents.news_agent import news_agent_node
from app.agents.risk_agent import risk_agent_node
from app.agents.portfolio_agent import portfolio_agent_node
from app.agents.memory_agent import memory_agent_node
from app.agents.alert_agent import alert_agent_node
from app.core.config import get_settings
from app.core.dependencies import get_redis_client

settings = get_settings()


def _route_after_supervisor(state: AgentState) -> str:
    next_agent = state.get("current_agent", "FINISH")
    if next_agent == "FINISH" or next_agent is None:
        return "FINISH"
    return next_agent


def _build_base_graph() -> StateGraph:
    workflow = StateGraph(AgentState)

    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("market_agent", market_agent_node)
    workflow.add_node("technical_analysis_agent", technical_agent_node)
    workflow.add_node("news_agent", news_agent_node)
    workflow.add_node("risk_agent", risk_agent_node)
    workflow.add_node("portfolio_agent", portfolio_agent_node)
    workflow.add_node("memory_agent", memory_agent_node)
    workflow.add_node("alert_agent", alert_agent_node)

    workflow.set_entry_point("supervisor")

    workflow.add_conditional_edges(
        "supervisor",
        _route_after_supervisor,
        {
            "market_agent": "market_agent",
            "technical_analysis_agent": "technical_analysis_agent",
            "news_agent": "news_agent",
            "risk_agent": "risk_agent",
            "portfolio_agent": "portfolio_agent",
            "memory_agent": "memory_agent",
            "alert_agent": "alert_agent",
            "FINISH": END,
        },
    )

    agents = [
        "market_agent",
        "technical_analysis_agent",
        "news_agent",
        "risk_agent",
        "portfolio_agent",
        "memory_agent",
        "alert_agent",
    ]
    for agent in agents:
        workflow.add_edge(agent, "supervisor")

    return workflow


def build_market_analysis_graph():
    workflow = _build_base_graph()
    return workflow.compile()


def build_chat_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("memory_agent", memory_agent_node)

    workflow.set_entry_point("supervisor")

    workflow.add_conditional_edges(
        "supervisor",
        _route_after_supervisor,
        {
            "memory_agent": "memory_agent",
            "FINISH": END,
            "market_agent": "supervisor",
            "technical_analysis_agent": "supervisor",
            "news_agent": "supervisor",
            "risk_agent": "supervisor",
            "portfolio_agent": "supervisor",
            "alert_agent": "supervisor",
        },
    )

    workflow.add_edge("memory_agent", END)

    return workflow.compile()


class AgentOrchestrator:
    def __init__(self, redis_client: Redis | None = None):
        self.redis: Redis | None = redis_client
        self.market_graph = build_market_analysis_graph()
        self.chat_graph = build_chat_graph()
        self.memory = MemorySaver()

    async def _get_or_create_session(
        self, user_id: str, session_id: str
    ) -> dict[str, Any]:
        if self.redis is None:
            return {"context": {}, "user_preferences": {}}
        key = f"agent:session:{user_id}:{session_id}"
        raw = await self.redis.get(key)
        if raw:
            try:
                return json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                pass
        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "context": {},
            "user_preferences": {},
        }
        await self.redis.setex(key, 3600, json.dumps(session_data))
        return session_data

    async def _save_session(
        self, user_id: str, session_id: str, data: dict[str, Any]
    ) -> None:
        if self.redis is None:
            return
        key = f"agent:session:{user_id}:{session_id}"
        await self.redis.setex(key, 3600, json.dumps(data, default=str))

    async def route_query(self, query: str, user_id: str) -> str:
        llm = ChatOpenAI(model=settings.OPENAI_MODEL, temperature=0)
        from app.agents.supervisor import SUPERVISOR_SYSTEM_PROMPT, SupervisorDecision
        structured_llm = llm.with_structured_output(SupervisorDecision)
        decision: SupervisorDecision = structured_llm.invoke([
            {"role": "system", "content": SUPERVISOR_SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ])
        return decision.next_agent

    async def process_message(
        self, message: str, user_id: str, session_id: str
    ) -> dict[str, Any]:
        session_data = await self._get_or_create_session(user_id, session_id)

        if "messages" not in session_data:
            session_data["messages"] = []
        session_data["messages"].append({
            "role": "user",
            "content": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        initial_state: AgentState = {
            "messages": [
                {"role": "user", "content": message},
            ],
            "current_agent": None,
            "session_id": session_id,
            "user_id": user_id,
            "context": session_data.get("context", {}),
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
            "context_memories": session_data.get("context_memories"),
            "user_preferences": session_data.get("user_preferences"),
            "triggered_alerts": None,
            "alert_recommendations": None,
            "iteration_count": 0,
        }

        config = {
            "configurable": {"thread_id": session_id},
            "recursion_limit": 25,
        }

        result = await self.market_graph.ainvoke(initial_state, config)

        final_response = result.get("final_response")
        if not final_response:
            agent_outputs = result.get("agent_outputs", {})
            parts = []
            for agent_name, output in agent_outputs.items():
                if isinstance(output, dict):
                    resp = output.get("response", "")
                    if resp:
                        parts.append(f"[{agent_name}]: {resp}")
            if parts:
                final_response = "\n\n".join(parts)
            else:
                final_response = "I've analyzed your request using multiple agents. Please let me know if you need more specific information."

        session_data["messages"].append({
            "role": "assistant",
            "content": final_response,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        if result.get("context_memories"):
            session_data["context_memories"] = result["context_memories"]
        if result.get("user_preferences"):
            session_data["user_preferences"] = result["user_preferences"]

        await self._save_session(user_id, session_id, session_data)

        return {
            "session_id": session_id,
            "response": final_response,
            "agents_used": list(result.get("agent_outputs", {}).keys()),
            "data": {
                "technical_summary": result.get("technical_summary"),
                "trend_direction": result.get("trend_direction"),
                "indicators": result.get("indicators"),
                "news_summary": result.get("news_summary"),
                "sentiment_score": result.get("sentiment_score"),
                "risk_assessment": result.get("risk_assessment"),
                "suggested_position_size": result.get("suggested_position_size"),
                "stop_loss": result.get("stop_loss"),
                "risk_reward_ratio": result.get("risk_reward_ratio"),
                "portfolio_summary": result.get("portfolio_summary"),
                "triggered_alerts": result.get("triggered_alerts"),
            },
        }

    async def process_message_stream(
        self, message: str, user_id: str, session_id: str
    ) -> AsyncGenerator[str, None]:
        session_data = await self._get_or_create_session(user_id, session_id)

        initial_state: AgentState = {
            "messages": [
                {"role": "user", "content": message},
            ],
            "current_agent": None,
            "session_id": session_id,
            "user_id": user_id,
            "context": session_data.get("context", {}),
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
            "context_memories": session_data.get("context_memories"),
            "user_preferences": session_data.get("user_preferences"),
            "triggered_alerts": None,
            "alert_recommendations": None,
            "iteration_count": 0,
        }

        config = {
            "configurable": {"thread_id": session_id},
            "recursion_limit": 25,
        }

        async for event in self.market_graph.astream_events(initial_state, config, version="v1"):
            event_name = event.get("event", "")
            if event_name == "on_chain_start":
                node_name = event.get("name", "")
                if node_name in (
                    "supervisor", "market_agent", "technical_analysis_agent",
                    "news_agent", "risk_agent", "portfolio_agent",
                    "memory_agent", "alert_agent",
                ):
                    yield f"AGENT:{node_name}"
            elif event_name == "on_chat_model_end":
                data = event.get("data", {})
                output = data.get("output", None)
                if output and hasattr(output, "content") and output.content:
                    yield f"TOKEN:{output.content}"

        result = await self.market_graph.ainvoke(initial_state, config)
        final = result.get("final_response", "Processing complete.")
        yield f"DONE:{final}"
