import os
import asyncio
import pytest

os.environ.setdefault("LLM_PROVIDER", "deepseek")
os.environ.setdefault("LLM_API_KEY", "test-key")
os.environ.setdefault("PROTEIN_BACKEND", "mock")


@pytest.fixture(autouse=True)
def _tmp_db(monkeypatch, tmp_path):
    """Per-test temp SQLite + reset module-level engine cache so each test gets a clean DB."""
    db_file = tmp_path / "test.db"
    monkeypatch.setenv("SQLITE_PATH", str(db_file))

    # Create tables before test runs
    from sqlalchemy.ext.asyncio import create_async_engine
    from app.storage.models import Base
    async def _init():
        eng = create_async_engine(f"sqlite+aiosqlite:///{db_file}")
        async with eng.begin() as c:
            await c.run_sync(Base.metadata.create_all)
        await eng.dispose()
    asyncio.run(_init())

    # Reset module-level singleton engine cache so each test instantiates fresh
    import app.storage.db as db_mod
    db_mod._engine = None
    db_mod._maker = None
    yield
