import json
import pytest
from httpx import AsyncClient, ASGITransport
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from app.main import create_app
from app.agent import llm as llm_module


@pytest.fixture
async def client(monkeypatch):
    def fake_get_llm():
        return FakeMessagesListChatModel(responses=[
            AIMessage(content="", tool_calls=[{
                "id": "c1", "name": "predict_protein_properties", "args": {"sequence": "MKLVTV"},
            }]),
            AIMessage(content="完成。"),
        ])
    monkeypatch.setattr(llm_module, "get_llm", fake_get_llm)
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        yield c


async def test_chat_stream_returns_sse_with_tool_events(client):
    r = await client.post("/api/sessions")
    assert r.status_code == 200
    sid = r.json()["id"]

    async with client.stream("POST", "/api/chat/stream", json={"session_id": sid, "message": "hi"}) as r:
        assert r.status_code == 200
        assert "text/event-stream" in r.headers["content-type"]
        events = []
        async for chunk in r.aiter_text():
            for line in chunk.splitlines():
                if line.startswith("data: "):
                    events.append(json.loads(line[6:]))
        types = [e["type"] for e in events]
        assert "tool_call" in types
        assert "tool_result" in types
        assert types[-1] == "done"
