from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from app.agent.llm import get_llm
from app.agent.nodes import make_llm_node, route_tools
from app.agent.state import AgentState
from app.tools import TOOLS


def build_graph(checkpointer, llm=None):
    llm = llm or get_llm()
    g = StateGraph(AgentState)
    g.add_node("llm", make_llm_node(llm))
    g.add_node("tools", ToolNode(TOOLS))
    g.set_entry_point("llm")
    g.add_conditional_edges("llm", route_tools, {"tools": "tools", "end": END})
    g.add_edge("tools", "llm")
    return g.compile(checkpointer=checkpointer)
