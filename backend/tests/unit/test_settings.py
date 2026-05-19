from app.config.settings import Settings


def test_settings_loads_from_env(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("LLM_API_KEY", "k")
    monkeypatch.setenv("PROTEIN_BACKEND", "mock")
    monkeypatch.setenv("SQLITE_PATH", ":memory:")
    s = Settings()
    assert s.llm_provider == "deepseek"
    assert s.protein_backend == "mock"
    assert s.cors_origins == ["http://localhost:5173"]


def test_settings_invalid_backend_raises(monkeypatch):
    monkeypatch.setenv("PROTEIN_BACKEND", "nope")
    monkeypatch.setenv("LLM_API_KEY", "k")
    import pytest
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Settings()
