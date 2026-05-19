import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver

from app.agent.graph import build_graph


@pytest.fixture
def fake_llm_with_tool_call():
    # Round 1: LLM emits tool_use; Round 2: LLM emits final text
    return FakeMessagesListChatModel(responses=[
        AIMessage(
            content="",
            tool_calls=[{
                "id": "call_1",
                "name": "predict_protein_properties",
                "args": {"sequence": "MKLVTV"},
            }],
        ),
        AIMessage(content="该蛋白长度 6，分子量 ~702 Da。"),
    ])


async def test_agent_invokes_tool_and_returns_text(fake_llm_with_tool_call):
    graph = build_graph(checkpointer=MemorySaver(), llm=fake_llm_with_tool_call)
    config = {"configurable": {"thread_id": "t1"}}
    result = await graph.ainvoke(
        {"messages": [HumanMessage(content="预测 MKLVTV 的性质")]},
        config=config,
    )
    msgs = result["messages"]
    # human → ai(tool_call) → tool → ai(final)
    assert isinstance(msgs[-1], AIMessage)
    assert "6" in msgs[-1].content or "702" in msgs[-1].content
    # tool message present
    assert any(isinstance(m, ToolMessage) for m in msgs)
