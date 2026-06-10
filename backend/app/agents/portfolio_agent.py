from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.state import AgentState
from app.agents.tools import portfolio_tools
from app.core.config import get_settings

settings = get_settings()

PORTFOLIO_AGENT_SYSTEM_PROMPT = """You are the Portfolio Agent in an Agentic Trading Copilot.
Your role is to analyze portfolio health, review trade history, and suggest rebalancing.

Available tools:
- get_portfolio_summary(user_id): Get portfolio positions, P&L, and exposure
- get_trade_history(user_id, symbol): Get past trade records
- calculate_position_size(capital, risk_percent, entry_price, stop_loss): Help with position planning

Analyze the portfolio data and provide:
- Overall portfolio health assessment
- Key performance metrics
- Concentration risks
- Rebalancing recommendations if needed"""


def portfolio_agent_node(state: AgentState) -> dict:
    model = settings.OPENAI_MODEL
    llm = ChatOpenAI(model=model, temperature=0)
    llm_with_tools = llm.bind_tools(portfolio_tools)

    messages = [SystemMessage(content=PORTFOLIO_AGENT_SYSTEM_PROMPT)]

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
            for t in portfolio_tools:
                if t.name == tool_name:
                    try:
                        result = t.invoke(tool_args)
                        tool_outputs[tool_name] = result
                    except ToolException as e:
                        tool_outputs[tool_name] = {"error": str(e)}
                    break

    summary = response.content if response.content else "Portfolio analysis completed."

    return {
        "agent_outputs": {
            **state.get("agent_outputs", {}),
            "portfolio_agent": {
                "response": summary,
                "tool_outputs": tool_outputs,
            },
        },
        "portfolio_summary": tool_outputs.get("get_portfolio_summary"),
        "performance": {},
        "recommendations": [],
    }
