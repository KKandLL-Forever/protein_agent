from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from app.agent import llm as _llm_module
from app.agent.nodes import make_llm_node, make_planner_node, route_tools
from app.agent.state import AgentState
from app.tools import TOOLS


def build_graph(checkpointer, llm=None):
    llm = llm or _llm_module.get_llm()
    g = StateGraph(AgentState)
    g.add_node("planner", make_planner_node(llm))
    g.add_node("llm", make_llm_node(llm))
    g.add_node("tools", ToolNode(TOOLS))
    g.set_entry_point("planner")
    g.add_edge("planner", "llm")
    g.add_conditional_edges("llm", route_tools, {"tools": "tools", "end": END})
    g.add_edge("tools", "llm")
    return g.compile(checkpointer=checkpointer)


import json
import uuid
from typing import AsyncIterator
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from app.storage.repositories import MessageRepository


async def stream_chat(
    *,
    graph,
    session_id: str,
    user_message: str,
    message_repo: MessageRepository,
) -> AsyncIterator[dict]:
    """Run agent and emit SSE-shaped events. At end, persist business messages."""
    await message_repo.append(session_id=session_id, role="user", content=user_message)

    initial = {"messages": [HumanMessage(content=user_message)]}
    config = {"configurable": {"thread_id": session_id}}

    new_messages: list = []
    reasoning_buffer = ""
    current_plan: dict | None = None
    async for event in graph.astream_events(initial, config=config, version="v2"):
        kind = event["event"]
        if kind == "on_chain_end" and event.get("name") == "planner":
            plan_obj = (event.get("data", {}) or {}).get("output", {}) or {}
            plan_val = plan_obj.get("plan") if isinstance(plan_obj, dict) else None
            if plan_val is not None:
                current_plan = (
                    plan_val.model_dump() if hasattr(plan_val, "model_dump") else plan_val
                )
                yield {"type": "plan", "plan": current_plan}
        elif kind == "on_chat_model_stream":
            # Skip token stream from the planner node — its raw JSON output is consumed
            # via on_chain_end ("plan" event), not as user-visible tokens.
            if (event.get("metadata") or {}).get("langgraph_node") == "planner":
                continue
            chunk = event["data"]["chunk"]
            reasoning = (getattr(chunk, "additional_kwargs", None) or {}).get("reasoning_content")
            if reasoning:
                reasoning_buffer += reasoning
                yield {"type": "reasoning_token", "content": reasoning}
            if chunk.content:
                yield {"type": "token", "content": chunk.content}
        elif kind == "on_chat_model_end":
            # Skip planner's chat-model-end too — we don't want its raw JSON in messages.
            if (event.get("metadata") or {}).get("langgraph_node") == "planner":
                reasoning_buffer = ""  # discard any planner-side reasoning
                continue
            msg = event["data"]["output"]
            final_reasoning = reasoning_buffer or (
                (getattr(msg, "additional_kwargs", None) or {}).get("reasoning_content", "")
            )
            setattr(msg, "_reasoning", final_reasoning or None)
            reasoning_buffer = ""
            new_messages.append(msg)
            if final_reasoning:
                yield {"type": "reasoning_done"}
            if getattr(msg, "tool_calls", None):
                for tc in msg.tool_calls:
                    yield {"type": "tool_call", "id": tc["id"], "name": tc["name"], "args": tc["args"]}
            else:
                yield {"type": "message_done"}
        elif kind == "on_tool_end":
            output = event["data"]["output"]
            tm = output if isinstance(output, ToolMessage) else None
            if tm:
                new_messages.append(tm)
                try:
                    payload = json.loads(tm.content) if isinstance(tm.content, str) else tm.content
                except Exception:
                    payload = {"raw": str(tm.content)}
                yield {
                    "type": "tool_result",
                    "id": tm.tool_call_id or str(uuid.uuid4()),
                    "result": payload,
                }

    plan_attached = False
    for m in new_messages:
        if isinstance(m, AIMessage):
            await message_repo.append(
                session_id=session_id,
                role="assistant",
                content=m.content or "",
                tool_calls=[
                    {"id": tc["id"], "name": tc["name"], "args": tc["args"]}
                    for tc in (m.tool_calls or [])
                ] or None,
                reasoning=getattr(m, "_reasoning", None),
                plan=current_plan if not plan_attached else None,
            )
            plan_attached = True
        elif isinstance(m, ToolMessage):
            content = m.content if isinstance(m.content, str) else json.dumps(m.content, ensure_ascii=False)
            await message_repo.append(
                session_id=session_id,
                role="tool",
                content=content,
                tool_call_id=m.tool_call_id,
            )

    yield {"type": "done"}
