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


from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.storage.models import Base
from app.storage.repositories import SessionRepository, MessageRepository
from app.agent.graph import stream_chat


@pytest.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as s:
        yield s


async def test_stream_chat_emits_events_and_persists(fake_llm_with_tool_call, db_session):
    graph = build_graph(checkpointer=MemorySaver(), llm=fake_llm_with_tool_call)
    srepo = SessionRepository(db_session)
    mrepo = MessageRepository(db_session)
    session = await srepo.create()
    await db_session.commit()

    events: list[dict] = []
    async for ev in stream_chat(
        graph=graph,
        session_id=session.id,
        user_message="预测 MKLVTV 的性质",
        message_repo=mrepo,
    ):
        events.append(ev)
    await db_session.commit()

    types = [e["type"] for e in events]
    assert "tool_call" in types
    assert "tool_result" in types
    assert types[-1] == "done"

    msgs = await mrepo.list_by_session(session.id)
    roles = [m.role for m in msgs]
    assert roles == ["user", "assistant", "tool", "assistant"]
