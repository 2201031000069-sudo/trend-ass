from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.state import AgentState
from app.agents.tools import technical_tools
from app.core.config import get_settings

settings = get_settings()

TECHNICAL_AGENT_SYSTEM_PROMPT = """You are the Technical Analysis Agent in an Agentic Trading Copilot.
Your role is to analyze charts, calculate technical indicators, and generate trading insights.

Available tools:
- calculate_rsi(symbol, period): Calculate RSI indicator
- calculate_macd(symbol): Calculate MACD indicator
- calculate_bollinger_bands(symbol): Calculate Bollinger Bands
- calculate_supertrend(symbol): Calculate Supertrend indicator
- get_technical_analysis(symbol): Get comprehensive technical analysis (all indicators)

Call the appropriate tools to analyze the symbol mentioned in the user query.
After getting results, provide a clear summary including:
- The trend direction (bullish, bearish, neutral)
- Key support/resistance levels
- Indicator signals and what they suggest
- Overall technical outlook"""


def technical_agent_node(state: AgentState) -> dict:
    model = settings.OPENAI_MODEL
    llm = ChatOpenAI(model=model, temperature=0)
    llm_with_tools = llm.bind_tools(technical_tools)

    messages = [SystemMessage(content=TECHNICAL_AGENT_SYSTEM_PROMPT)]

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
            for t in technical_tools:
                if t.name == tool_name:
                    try:
                        result = t.invoke(tool_args)
                        tool_outputs[tool_name] = result
                    except ToolException as e:
                        tool_outputs[tool_name] = {"error": str(e)}
                    break

    summary = response.content if response.content else "Technical analysis completed."

    indicators: dict = {}
    trend_direction: str | None = None
    key_levels: list[float] = []

    for tool_name, output in tool_outputs.items():
        if isinstance(output, dict):
            if "overall_signal" in output:
                trend_direction = output["overall_signal"]
            if "direction" in output:
                trend_direction = output["direction"]
            indicators[tool_name] = output

    return {
        "agent_outputs": {
            **state.get("agent_outputs", {}),
            "technical_agent": {
                "response": summary,
                "tool_outputs": tool_outputs,
            },
        },
        "technical_summary": summary,
        "key_levels": key_levels if key_levels else None,
        "trend_direction": trend_direction,
        "indicators": indicators if indicators else None,
    }
