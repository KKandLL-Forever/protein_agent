from app.agent.events import encode_sse, ServerEvent


def test_encode_sse_token():
    raw = encode_sse({"type": "token", "content": "hi"})
    assert raw.startswith("data: ")
    assert raw.endswith("\n\n")
    assert '"type":"token"' in raw or '"type": "token"' in raw


def test_encode_sse_handles_unicode():
    raw = encode_sse({"type": "token", "content": "你好"})
    assert "你好" in raw
