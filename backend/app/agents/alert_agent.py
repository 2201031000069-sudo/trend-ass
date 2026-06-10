from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.state import AgentState
from app.agents.tools import news_tools
from app.core.config import get_settings

settings = get_settings()

ALERT_AGENT_SYSTEM_PROMPT = """You are the Alert Agent in an Agentic Trading Copilot.
Your role is to check user-defined alerts against current market data and notify about triggered conditions.

Analyze the user query and determine:
1. If the user wants to check existing alerts
2. If there are any triggered alert conditions
3. Recommendations based on triggered alerts

Provide clear notifications about any alerts that have been triggered."""


def evaluate_price_alert(
    current_price: float, condition: str, value: float
) -> bool:
    if condition == "above":
        return current_price > value
    elif condition == "below":
        return current_price < value
    elif condition == "crossed_above":
        return current_price > value
    elif condition == "crossed_below":
        return current_price < value
    return False


def evaluate_indicator_alert(
    indicator_value: float, condition: str, value: float
) -> bool:
    if condition == "above":
        return indicator_value > value
    elif condition == "below":
        return indicator_value < value
    return False


def alert_agent_node(state: AgentState) -> dict:
    model = settings.OPENAI_MODEL
    llm = ChatOpenAI(model=model, temperature=0)
    llm_with_tools = llm.bind_tools(news_tools)

    messages = [SystemMessage(content=ALERT_AGENT_SYSTEM_PROMPT)]

    for msg in state.get("messages", []):
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            from langchain_core.messages import AIMessage
            messages.append(AIMessage(content=content))

    response = llm_with_tools.invoke(messages)

    tool_outputs = {}
    if hasattr(response, "tool_calls") and response.tool_calls:
        from langchain_core.tools import ToolException
        for tc in response.tool_calls:
            tool_name = tc.get("name", "")
            tool_args = tc.get("args", {})
            for t in news_tools:
                if t.name == tool_name:
                    try:
                        result = t.invoke(tool_args)
                        tool_outputs[tool_name] = result
                    except ToolException as e:
                        tool_outputs[tool_name] = {"error": str(e)}
                    break

    summary = response.content if response.content else "Alert check completed."

    return {
        "agent_outputs": {
            **state.get("agent_outputs", {}),
            "alert_agent": {
                "response": summary,
                "tool_outputs": tool_outputs,
            },
        },
        "triggered_alerts": [],
        "alert_recommendations": [],
    }
