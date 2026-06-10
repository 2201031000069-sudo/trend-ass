import json
from datetime import datetime, timezone
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from redis.asyncio import Redis

from app.agents.state import AgentState
from app.core.config import get_settings
from app.core.dependencies import get_redis_client

settings = get_settings()

MEMORY_AGENT_SYSTEM_PROMPT = """You are the Memory Agent in an Agentic Trading Copilot.
Your role is to store and retrieve user preferences, past queries, and trading style.

Analyze the current conversation and:
1. Extract key user preferences (trading style, risk tolerance, preferred symbols, timeframes)
2. Save important context from this interaction
3. Retrieve any relevant past memories that could help other agents

Store concise, structured memory entries that will be useful for future interactions."""

MEMORY_PREFIX = "agent:memory"
USER_PREFS_KEY = "agent:user_prefs"


async def _get_relevant_memories(
    user_id: str, query: str, redis: Redis, limit: int = 5
) -> list[dict[str, Any]]:
    pattern = f"{MEMORY_PREFIX}:{user_id}:*"
    keys = await redis.keys(pattern)
    if not keys:
        return []
    memories: list[dict[str, Any]] = []
    for key in keys[-10:]:
        raw = await redis.get(key)
        if raw:
            try:
                mem = json.loads(raw)
                memories.append(mem)
            except (json.JSONDecodeError, TypeError):
                pass
    memories.sort(key=lambda m: m.get("timestamp", ""), reverse=True)
    return memories[:limit]


async def _save_memory(
    user_id: str, key: str, memory: dict[str, Any], redis: Redis, ttl: int = 86400
) -> None:
    mem_key = f"{MEMORY_PREFIX}:{user_id}:{key}"
    await redis.setex(mem_key, ttl, json.dumps(memory, default=str))


async def _get_user_preferences(user_id: str, redis: Redis) -> dict[str, Any]:
    raw = await redis.get(f"{USER_PREFS_KEY}:{user_id}")
    if raw:
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            pass
    return {}


async def _save_user_preferences(
    user_id: str, preferences: dict[str, Any], redis: Redis
) -> None:
    await redis.setex(f"{USER_PREFS_KEY}:{user_id}", 604800, json.dumps(preferences, default=str))


def memory_agent_node(state: AgentState) -> dict:
    import asyncio

    user_id = state.get("user_id", "default")
    session_id = state.get("session_id", "default")

    model = settings.OPENAI_MODEL
    llm = ChatOpenAI(model=model, temperature=0)

    messages = [SystemMessage(content=MEMORY_AGENT_SYSTEM_PROMPT)]

    for msg in state.get("messages", []):
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            from langchain_core.messages import AIMessage
            messages.append(AIMessage(content=content))

    response = llm.invoke(messages)

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    redis: Redis | None = None
    memories: list[dict[str, Any]] = []
    user_prefs: dict[str, Any] = {}

    async def _do_memory_ops():
        nonlocal redis, memories, user_prefs
        try:
            redis = await get_redis_client()
            last_query = ""
            for msg in reversed(state.get("messages", [])):
                if msg.get("role") == "user":
                    last_query = msg.get("content", "")
                    break
            memories = await _get_relevant_memories(user_id, last_query, redis)
            user_prefs = await _get_user_preferences(user_id, redis)

            memory_entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "session_id": session_id,
                "query": last_query,
                "summary": response.content[:500] if response.content else "",
            }
            await _save_memory(user_id, f"session_{session_id}", memory_entry, redis)
        except Exception:
            memories = []
            user_prefs = {}

    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        loop.run_until_complete(_do_memory_ops())
    else:
        asyncio.run(_do_memory_ops())

    return {
        "agent_outputs": {
            **state.get("agent_outputs", {}),
            "memory_agent": {
                "response": response.content if response.content else "Memory processed.",
            },
        },
        "context_memories": memories if memories else None,
        "user_preferences": user_prefs if user_prefs else None,
    }
