from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.agent.plan import Plan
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


_PLANNER_SYSTEM = """你是任务规划助手。仔细看用户的请求,如果它需要多步操作(例如:先查询 UniProt 再预测结构再分析性质),请输出 2-5 步的执行计划。

可用工具:
- predict_protein_properties: 计算 Biopython 性质(分子量/pI/疏水性)
- fetch_uniprot_entry: 按 UniProt ID 查询条目
- predict_protein_structure: 用 ESMFold 预测 3D 结构

如果用户请求简单(单一工具或纯对话),返回空 steps 列表。

只输出 JSON,不输出其他内容。"""


def make_planner_node(llm: BaseChatModel):
    try:
        planner_llm = llm.with_structured_output(Plan)
    except Exception:
        async def noop_planner(state: AgentState) -> dict:
            return {"plan": None}
        return noop_planner

    async def planner_node(state: AgentState) -> dict:
        user_msg = next((m for m in state["messages"] if m.type == "human"), None)
        if not user_msg:
            return {"plan": None}
        try:
            plan = await planner_llm.ainvoke(
                [
                    SystemMessage(content=_PLANNER_SYSTEM),
                    HumanMessage(content=user_msg.content),
                ]
            )
        except Exception:
            # planning is best-effort; fall back to no plan on any failure
            return {"plan": None}
        if plan is None or not getattr(plan, "steps", None):
            return {"plan": None}
        return {"plan": plan}

    return planner_node
