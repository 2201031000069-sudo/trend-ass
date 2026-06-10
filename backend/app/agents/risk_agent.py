from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.state import AgentState
from app.agents.tools import risk_tools
from app.core.config import get_settings

settings = get_settings()

RISK_AGENT_SYSTEM_PROMPT = """You are the Risk Management Agent in an Agentic Trading Copilot.
Your role is to assess trade risk, suggest position sizing, and recommend stop loss placement.

Available tools:
- calculate_position_size(capital, risk_percent, entry_price, stop_loss): Calculate optimal position size
- calculate_risk_reward(entry, target, stop): Calculate risk/reward ratio

Analyze the trade details from the user query and provide:
- Risk assessment (low, medium, high)
- Suggested position size (number of shares/contracts)
- Recommended stop loss level
- Risk/reward ratio
- Overall risk rating"""


def risk_agent_node(state: AgentState) -> dict:
    model = settings.OPENAI_MODEL
    llm = ChatOpenAI(model=model, temperature=0)
    llm_with_tools = llm.bind_tools(risk_tools)

    messages = [SystemMessage(content=RISK_AGENT_SYSTEM_PROMPT)]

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
            for t in risk_tools:
                if t.name == tool_name:
                    try:
                        result = t.invoke(tool_args)
                        tool_outputs[tool_name] = result
                    except ToolException as e:
                        tool_outputs[tool_name] = {"error": str(e)}
                    break

    summary = response.content if response.content else "Risk assessment completed."

    suggested_position_size: int | None = None
    stop_loss: float | None = None
    risk_reward_ratio: float | None = None

    for tool_name, output in tool_outputs.items():
        if isinstance(output, dict):
            if "shares" in output:
                suggested_position_size = output["shares"]
            if "stop_loss" in output:
                stop_loss = output["stop_loss"]
            if "ratio" in output:
                risk_reward_ratio = output["ratio"]

    return {
        "agent_outputs": {
            **state.get("agent_outputs", {}),
            "risk_agent": {
                "response": summary,
                "tool_outputs": tool_outputs,
            },
        },
        "risk_assessment": summary,
        "suggested_position_size": suggested_position_size,
        "stop_loss": stop_loss,
        "risk_reward_ratio": risk_reward_ratio,
    }
