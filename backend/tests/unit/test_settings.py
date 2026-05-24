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


def test_settings_structure_backend_defaults(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "k")
    monkeypatch.delenv("STRUCTURE_BACKEND", raising=False)
    s = Settings(_env_file=None)  # ignore user's .env to test pure defaults
    assert s.structure_backend == "mock"
    assert s.replicate_api_token is None


def test_settings_structure_backend_replicate(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "k")
    monkeypatch.setenv("STRUCTURE_BACKEND", "replicate")
    monkeypatch.setenv("REPLICATE_API_TOKEN", "r8_xxx")
    monkeypatch.setenv("REPLICATE_ESMFOLD_VERSION", "abc123")
    s = Settings()
    assert s.structure_backend == "replicate"
    assert s.replicate_api_token == "r8_xxx"
    assert s.replicate_esmfold_version == "abc123"
