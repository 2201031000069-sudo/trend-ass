from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.state import AgentState, SupervisorDecision
from app.core.config import get_settings

settings = get_settings()

SUPERVISOR_SYSTEM_PROMPT = """You are the supervisor agent in an Agentic Trading Copilot system.
Your job is to analyze the user's query and route it to the most appropriate specialist agent.

Available agents:
- market_agent: Handles stock quotes, historical data, option chains, market depth, symbol search. Use when user asks about current prices, charts, options data, or market data.
- technical_analysis_agent: Handles technical indicators (RSI, MACD, Bollinger Bands, Supertrend), chart patterns, and comprehensive technical analysis. Use when user asks about technical analysis, indicators, chart patterns, trends.
- news_agent: Handles market news, company news, sentiment analysis, market summaries. Use when user asks about news, sentiment, market outlook.
- risk_agent: Handles position sizing, risk/reward calculations, stop loss suggestions. Use when user asks about risk management, position size, stop loss, risk assessment.
- portfolio_agent: Handles portfolio summaries, trade history, performance analysis. Use when user asks about portfolio, P&L, positions, trade history.
- memory_agent: Stores and retrieves user preferences, past queries, trading style. Use for saving user preferences or recalling past context.
- alert_agent: Handles price alerts, indicator alerts, breakout alerts. Use when user asks about setting or checking alerts.
- FINISH: Use when the query has been fully answered or no agent is needed.

Analyze the conversation history and current query carefully. Choose the single most appropriate next agent."""


def supervisor_node(state: AgentState) -> dict:
    model = settings.OPENAI_MODEL
    llm = ChatOpenAI(model=model, temperature=0)
    structured_llm = llm.with_structured_output(SupervisorDecision)

    messages = [SystemMessage(content=SUPERVISOR_SYSTEM_PROMPT)]

    for msg in state.get("messages", []):
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            from langchain_core.messages import AIMessage
            messages.append(AIMessage(content=content))

    recent_context = []
    if state.get("context_memories"):
        for mem in state["context_memories"][-3:]:
            recent_context.append(f"- {mem.get('content', '')}")
    if recent_context:
        messages.append(
            SystemMessage(
                content=f"Relevant context from memory:\n" + "\n".join(recent_context)
            )
        )

    if state.get("agent_outputs"):
        outputs_summary = []
        for agent_name, output in state["agent_outputs"].items():
            if isinstance(output, str):
                outputs_summary.append(f"{agent_name}: {output[:200]}")
        if outputs_summary:
            messages.append(
                SystemMessage(
                    content="Previous agent outputs:\n" + "\n".join(outputs_summary)
                )
            )

    decision: SupervisorDecision = structured_llm.invoke(messages)

    return {
        "current_agent": decision.next_agent,
        **({"final_response": None} if decision.next_agent != "FINISH" else {}),
    }
