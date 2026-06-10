from typing import Any, Literal
from pydantic import BaseModel, Field

from typing_extensions import TypedDict


class SupervisorDecision(BaseModel):
    next_agent: Literal[
        "market_agent",
        "technical_analysis_agent",
        "news_agent",
        "risk_agent",
        "portfolio_agent",
        "memory_agent",
        "alert_agent",
        "FINISH",
    ] = Field(description="The next agent to route the query to")
    reasoning: str = Field(description="Reasoning for choosing this agent")


class AgentResponse(BaseModel):
    agent_name: str
    output: str
    data: dict[str, Any] | None = None
    tokens_used: int = 0


class AgentState(TypedDict):
    messages: list[dict[str, Any]]
    current_agent: str | None
    session_id: str
    user_id: str
    context: dict[str, Any]
    agent_outputs: dict[str, Any]
    final_response: str | None
    technical_summary: str | None
    key_levels: list[float] | None
    trend_direction: str | None
    indicators: dict[str, Any] | None
    news_summary: str | None
    sentiment_score: float | None
    key_events: list[str] | None
    risk_assessment: str | None
    suggested_position_size: int | None
    stop_loss: float | None
    risk_reward_ratio: float | None
    portfolio_summary: dict[str, Any] | None
    performance: dict[str, Any] | None
    recommendations: list[str] | None
    context_memories: list[dict[str, Any]] | None
    user_preferences: dict[str, Any] | None
    triggered_alerts: list[dict[str, Any]] | None
    alert_recommendations: list[str] | None
    iteration_count: int
