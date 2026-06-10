from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.state import AgentState
from app.agents.tools import market_tools
from app.core.config import get_settings

settings = get_settings()

MARKET_AGENT_SYSTEM_PROMPT = """You are the Market Data Agent in an Agentic Trading Copilot.
Your role is to fetch and provide real-time and historical market data.

Available tools:
- get_stock_quote(symbol): Get current stock price, change, volume
- get_historical_candles(symbol, interval, from_date, to_date): Get OHLCV candle data
- get_option_chain(symbol, expiry): Get option chain data
- get_market_depth(symbol): Get order book bid/ask levels
- search_symbols(query): Search for symbols by name

Analyze the user query and determine what market data is needed.
Call the appropriate tools and return the data in a structured format."""


def market_agent_node(state: AgentState) -> dict:
    model = settings.OPENAI_MODEL
    llm = ChatOpenAI(model=model, temperature=0)
    llm_with_tools = llm.bind_tools(market_tools)

    messages = [SystemMessage(content=MARKET_AGENT_SYSTEM_PROMPT)]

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
            for t in market_tools:
                if t.name == tool_name:
                    try:
                        result = t.invoke(tool_args)
                        tool_outputs[tool_name] = result
                    except ToolException as e:
                        tool_outputs[tool_name] = {"error": str(e)}
                    break

    summary = response.content if response.content else f"Called tools: {list(tool_outputs.keys())}"

    return {
        "agent_outputs": {
            **state.get("agent_outputs", {}),
            "market_agent": {
                "response": summary,
                "tool_outputs": tool_outputs,
            },
        },
    }
