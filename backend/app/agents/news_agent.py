from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.state import AgentState
from app.agents.tools import news_tools
from app.core.config import get_settings

settings = get_settings()

NEWS_AGENT_SYSTEM_PROMPT = """You are the News & Sentiment Agent in an Agentic Trading Copilot.
Your role is to fetch news, analyze market sentiment, and summarize market context.

Available tools:
- get_news(symbol): Get the latest news and headlines for a symbol
- get_market_summary(): Get today's overall market conditions summary

After fetching news, analyze the sentiment and identify key events that may impact trading.
Provide a balanced view of bullish and bearish factors."""


def news_agent_node(state: AgentState) -> dict:
    model = settings.OPENAI_MODEL
    llm = ChatOpenAI(model=model, temperature=0)
    llm_with_tools = llm.bind_tools(news_tools)

    messages = [SystemMessage(content=NEWS_AGENT_SYSTEM_PROMPT)]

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

    summary = response.content if response.content else "News analysis completed."

    return {
        "agent_outputs": {
            **state.get("agent_outputs", {}),
            "news_agent": {
                "response": summary,
                "tool_outputs": tool_outputs,
            },
        },
        "news_summary": summary,
        "sentiment_score": 0.5,
        "key_events": [],
    }
