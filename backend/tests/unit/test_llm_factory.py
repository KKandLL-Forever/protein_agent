def test_get_llm_returns_deepseek(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("LLM_MODEL", "deepseek-chat")
    monkeypatch.setenv("LLM_API_KEY", "x")
    from app.agent.llm import get_llm
    llm = get_llm()
    # langchain_deepseek.ChatDeepSeek exposes 'model' attr
    assert getattr(llm, "model_name", getattr(llm, "model", None)) is not None


def test_get_llm_unknown_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "deepseek")  # valid env-validated value
    import pytest
    from app.agent.llm import _create
    with pytest.raises(ValueError):
        _create("mystery", "m", "k")


def test_get_llm_respects_base_url(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("LLM_MODEL", "deepseek-chat")
    monkeypatch.setenv("LLM_API_KEY", "x")
    monkeypatch.setenv("LLM_BASE_URL", "https://proxy.example.com/v1")
    from app.agent.llm import get_llm
    llm = get_llm()
    # ChatDeepSeek stores the override on api_base / base_url depending on version
    found = (
        getattr(llm, "api_base", None)
        or getattr(llm, "openai_api_base", None)
        or getattr(llm, "base_url", None)
    )
    assert found == "https://proxy.example.com/v1"
