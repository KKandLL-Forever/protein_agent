from langchain_core.language_models import BaseChatModel

from app.agent.state import AgentState
from app.tools import TOOLS


def make_llm_node(llm: BaseChatModel):
    try:
        bound = llm.bind_tools(TOOLS)
    except NotImplementedError:
        # Fake/test LLMs may not implement bind_tools; pre-recorded responses
        # already include tool_calls so binding is unnecessary.
        bound = llm

    async def llm_node(state: AgentState) -> dict:
        response = await bound.ainvoke(state["messages"])
        return {"messages": [response]}

    return llm_node


def route_tools(state: AgentState) -> str:
    last = state["messages"][-1]
    if getattr(last, "tool_calls", None):
        return "tools"
    return "end"
