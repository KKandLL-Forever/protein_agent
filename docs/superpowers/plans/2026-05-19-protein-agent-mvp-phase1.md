# Protein Agent MVP — Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build end-to-end working conversational protein agent with mock inference backend and Biopython-based property prediction. User can chat, agent calls tools, results render in UI, history persists.

**Architecture:** FastAPI + LangGraph backend (single process, SQLite). Vite + React + TS frontend with SSE streaming. Mock inference backend means zero external dependencies for the entire loop except the LLM Provider. Two business tools (`predict_protein_properties`, `fetch_uniprot_entry`) wired via LangChain `@tool` adapters.

**Tech Stack:** Python 3.11, FastAPI, LangGraph, LangChain, SQLAlchemy 2.x async, aiosqlite, Alembic, Biopython, structlog, pytest, pytest-asyncio, httpx, tenacity, Vite, React 18, TypeScript, Zustand, shadcn/ui, Tailwind, Playwright.

**Reference spec:** `docs/superpowers/specs/2026-05-19-protein-agent-mvp-design.md`

---

## File Structure (locked-in decomposition)

```
backend/
├── pyproject.toml
├── alembic.ini
├── alembic/                     # migration scripts
│   └── env.py
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI entry + lifespan
│   ├── config/
│   │   └── settings.py          # pydantic-settings env model
│   ├── api/
│   │   ├── __init__.py
│   │   ├── chat.py              # POST /api/chat/stream (SSE)
│   │   ├── sessions.py          # GET /api/sessions, /api/sessions/{id}/messages
│   │   ├── health.py            # GET /api/health
│   │   └── schemas.py           # request/response Pydantic models
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── state.py             # AgentState TypedDict
│   │   ├── graph.py             # build_graph(checkpointer)
│   │   ├── nodes.py             # llm_node, sink_node
│   │   ├── llm.py               # get_llm() factory
│   │   └── events.py            # adapt LangGraph events → ServerEvent dicts
│   ├── tools/
│   │   ├── __init__.py          # TOOLS = [...]
│   │   ├── protein_properties.py
│   │   └── uniprot.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── models.py            # PropertyResult, UniProtEntry, DomainError
│   │   ├── protein_service.py
│   │   └── uniprot_service.py
│   ├── backends/
│   │   ├── __init__.py          # get_backend()
│   │   ├── base.py              # InferenceBackend Protocol
│   │   └── mock.py              # MockBackend
│   └── storage/
│       ├── __init__.py
│       ├── db.py                # engine, async_session_maker
│       ├── models.py            # Session, Message ORM
│       └── repositories.py      # SessionRepository, MessageRepository
└── tests/
    ├── conftest.py
    ├── unit/
    │   ├── test_protein_service.py
    │   ├── test_uniprot_service.py
    │   ├── test_mock_backend.py
    │   └── test_sse_encoder.py
    ├── integration/
    │   ├── test_agent_loop.py
    │   └── test_chat_api.py
    └── e2e/
        └── test_chat_flow.spec.ts  # Playwright (frontend repo)

frontend/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tailwind.config.ts
├── postcss.config.js
├── index.html
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── pages/ChatPage.tsx
│   ├── api/
│   │   ├── client.ts
│   │   └── chatStream.ts
│   ├── stores/chatStore.ts
│   ├── types/events.ts
│   ├── components/
│   │   ├── layout/AppShell.tsx
│   │   ├── chat/
│   │   │   ├── ChatPanel.tsx
│   │   │   ├── MessageList.tsx
│   │   │   ├── MessageBubble.tsx
│   │   │   ├── ToolCallCard.tsx
│   │   │   └── ToolResultCard.tsx
│   │   └── input/ChatInput.tsx
│   └── lib/utils.ts
└── tests/
    └── e2e/chat-flow.spec.ts
```

---

## Phase 1 Task List

26 tasks. Each task: write tests first, smallest implementation to pass, commit. Backend tasks 1-17; Frontend tasks 18-24; Integration/E2E tasks 25-26.

---

### Task 1: Backend project skeleton

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/.env.example`
- Create: `backend/.gitignore`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Create `backend/pyproject.toml`**

```toml
[project]
name = "protein-agent-backend"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.115",
  "uvicorn[standard]>=0.32",
  "pydantic>=2.9",
  "pydantic-settings>=2.6",
  "sqlalchemy[asyncio]>=2.0",
  "aiosqlite>=0.20",
  "alembic>=1.13",
  "langgraph>=0.2.40",
  "langgraph-checkpoint-sqlite>=2.0",
  "langchain>=0.3",
  "langchain-core>=0.3",
  "langchain-openai>=0.2",
  "langchain-deepseek>=0.1",
  "biopython>=1.84",
  "httpx>=0.27",
  "tenacity>=9.0",
  "structlog>=24.4",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.3",
  "pytest-asyncio>=0.24",
  "pytest-cov>=5.0",
  "ruff>=0.7",
  "black>=24.10",
  "mypy>=1.13",
  "httpx>=0.27",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.black]
line-length = 100
```

- [ ] **Step 2: Create `backend/app/__init__.py`** (empty file)

- [ ] **Step 3: Create `backend/app/main.py`**

```python
from fastapi import FastAPI

app = FastAPI(title="Protein Agent")


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 4: Create `backend/.env.example`**

```
LLM_PROVIDER=deepseek
LLM_MODEL=deepseek-chat
LLM_API_KEY=replace_me
PROTEIN_BACKEND=mock
SQLITE_PATH=./data/agent.db
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:5173
```

- [ ] **Step 5: Create `backend/.gitignore`**

```
__pycache__/
*.pyc
.venv/
.env
data/
.pytest_cache/
.coverage
.mypy_cache/
.ruff_cache/
```

- [ ] **Step 6: Create empty `backend/tests/__init__.py` and `backend/tests/conftest.py`**

`backend/tests/conftest.py`:
```python
import os
os.environ.setdefault("LLM_PROVIDER", "deepseek")
os.environ.setdefault("LLM_API_KEY", "test-key")
os.environ.setdefault("PROTEIN_BACKEND", "mock")
os.environ.setdefault("SQLITE_PATH", ":memory:")
```

- [ ] **Step 7: Install and smoke-test**

Run: `cd backend && python -m venv .venv && .venv\Scripts\activate && pip install -e ".[dev]"`
Then: `uvicorn app.main:app --port 8000` and `curl http://localhost:8000/api/health`
Expected: `{"status":"ok"}`

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "chore: backend skeleton with FastAPI health endpoint"
```

---

### Task 2: Settings module (pydantic-settings)

**Files:**
- Create: `backend/app/config/__init__.py`
- Create: `backend/app/config/settings.py`
- Test: `backend/tests/unit/test_settings.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_settings.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_settings.py -v`
Expected: ImportError on `app.config.settings`

- [ ] **Step 3: Create `backend/app/config/__init__.py`** (empty)

- [ ] **Step 4: Implement `backend/app/config/settings.py`**

```python
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    llm_provider: Literal["deepseek", "openai", "anthropic"] = "deepseek"
    llm_model: str = "deepseek-chat"
    llm_api_key: str

    protein_backend: Literal["mock", "hf", "local"] = "mock"
    hf_api_token: str | None = None

    sqlite_path: str = "./data/agent.db"
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])


def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/unit/test_settings.py -v`
Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add backend/app/config backend/tests/unit/test_settings.py
git commit -m "feat: settings module with pydantic-settings validation"
```

---

### Task 3: Storage — SQLAlchemy ORM models

**Files:**
- Create: `backend/app/storage/__init__.py`
- Create: `backend/app/storage/db.py`
- Create: `backend/app/storage/models.py`
- Test: `backend/tests/unit/test_storage_models.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_storage_models.py`:
```python
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select

from app.storage.models import Base, Session, Message


@pytest.fixture
async def session_maker():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    return async_sessionmaker(engine, expire_on_commit=False)


async def test_session_message_relationship(session_maker):
    async with session_maker() as db:
        s = Session(id="s1", title="t")
        m = Message(id="m1", session_id="s1", role="user", content="hi")
        db.add_all([s, m])
        await db.commit()

        rows = (await db.execute(select(Session).where(Session.id == "s1"))).scalars().all()
        assert rows[0].title == "t"

        msgs = (await db.execute(select(Message).where(Message.session_id == "s1"))).scalars().all()
        assert msgs[0].content == "hi"
        assert msgs[0].role == "user"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_storage_models.py -v`
Expected: ImportError

- [ ] **Step 3: Create `backend/app/storage/__init__.py`** (empty)

- [ ] **Step 4: Implement `backend/app/storage/models.py`**

```python
from datetime import datetime
from sqlalchemy import ForeignKey, String, Text, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Session(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, default="新对话")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp())

    messages: Mapped[list["Message"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="Message.created_at"
    )


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String)  # user | assistant | tool
    content: Mapped[str] = mapped_column(Text)
    tool_calls: Mapped[str | None] = mapped_column(Text, nullable=True)
    tool_call_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp())

    session: Mapped[Session] = relationship(back_populates="messages")
```

- [ ] **Step 5: Implement `backend/app/storage/db.py`**

```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.config.settings import get_settings

_engine = None
_maker = None


def _url() -> str:
    p = get_settings().sqlite_path
    return "sqlite+aiosqlite:///:memory:" if p == ":memory:" else f"sqlite+aiosqlite:///{p}"


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_async_engine(_url())
    return _engine


def get_session_maker() -> async_sessionmaker[AsyncSession]:
    global _maker
    if _maker is None:
        _maker = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _maker
```

- [ ] **Step 6: Run test to verify it passes**

Run: `pytest tests/unit/test_storage_models.py -v`
Expected: 1 passed

- [ ] **Step 7: Commit**

```bash
git add backend/app/storage backend/tests/unit/test_storage_models.py
git commit -m "feat: SQLAlchemy ORM models for Session and Message"
```

---

### Task 4: Alembic initial migration

**Files:**
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/script.py.mako`
- Create: `backend/alembic/versions/` (directory)
- Create: `backend/alembic/versions/0001_initial.py`

- [ ] **Step 1: Run `alembic init alembic`**

Run: `cd backend && alembic init alembic`
This generates `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/`

- [ ] **Step 2: Edit `backend/alembic.ini`**

Set `sqlalchemy.url = ` (leave empty — driven by env.py).

- [ ] **Step 3: Replace `backend/alembic/env.py`**

```python
import asyncio
from logging.config import fileConfig
from sqlalchemy.ext.asyncio import async_engine_from_config
from sqlalchemy import pool
from alembic import context

from app.storage.models import Base
from app.config.settings import get_settings

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _set_url() -> None:
    p = get_settings().sqlite_path
    url = "sqlite+aiosqlite:///:memory:" if p == ":memory:" else f"sqlite+aiosqlite:///{p}"
    config.set_main_option("sqlalchemy.url", url)


def run_migrations_offline() -> None:
    _set_url()
    context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    _set_url()
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
```

- [ ] **Step 4: Generate first migration**

Run: `cd backend && alembic revision --autogenerate -m "initial"`
This creates `backend/alembic/versions/<hash>_initial.py`. Rename it to `0001_initial.py` for clarity.

- [ ] **Step 5: Apply migration**

Run: `mkdir -p data && alembic upgrade head` (PowerShell: `New-Item -ItemType Directory -Force data; alembic upgrade head`)
Expected: creates `data/agent.db`, no errors.

- [ ] **Step 6: Verify schema**

Run: `python -c "import sqlite3; print(sqlite3.connect('data/agent.db').execute('SELECT name FROM sqlite_master WHERE type=\"table\"').fetchall())"`
Expected: `[('sessions',), ('messages',), ('alembic_version',)]`

- [ ] **Step 7: Commit**

```bash
git add backend/alembic.ini backend/alembic/
git commit -m "feat: alembic initial migration for sessions and messages"
```

---

### Task 5: Storage — repositories

**Files:**
- Create: `backend/app/storage/repositories.py`
- Test: `backend/tests/unit/test_repositories.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_repositories.py`:
```python
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.storage.models import Base
from app.storage.repositories import SessionRepository, MessageRepository


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as s:
        yield s


async def test_create_and_list_sessions(db):
    repo = SessionRepository(db)
    s = await repo.create(title="hello")
    await db.commit()
    found = await repo.list_all()
    assert len(found) == 1
    assert found[0].title == "hello"
    assert s.id


async def test_append_and_list_messages(db):
    srepo = SessionRepository(db)
    mrepo = MessageRepository(db)
    s = await srepo.create()
    await mrepo.append(session_id=s.id, role="user", content="hi")
    await mrepo.append(session_id=s.id, role="assistant", content="hello")
    await db.commit()
    msgs = await mrepo.list_by_session(s.id)
    assert [m.role for m in msgs] == ["user", "assistant"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_repositories.py -v`
Expected: ImportError on repositories module.

- [ ] **Step 3: Implement `backend/app/storage/repositories.py`**

```python
import json
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.storage.models import Session, Message


class SessionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, title: str = "新对话") -> Session:
        s = Session(id=str(uuid.uuid4()), title=title)
        self.db.add(s)
        await self.db.flush()
        return s

    async def get(self, session_id: str) -> Session | None:
        return await self.db.get(Session, session_id)

    async def list_all(self) -> list[Session]:
        result = await self.db.execute(select(Session).order_by(Session.updated_at.desc()))
        return list(result.scalars().all())


class MessageRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def append(
        self,
        *,
        session_id: str,
        role: str,
        content: str,
        tool_calls: list[dict] | None = None,
        tool_call_id: str | None = None,
    ) -> Message:
        m = Message(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role=role,
            content=content,
            tool_calls=json.dumps(tool_calls) if tool_calls else None,
            tool_call_id=tool_call_id,
        )
        self.db.add(m)
        await self.db.flush()
        return m

    async def list_by_session(self, session_id: str) -> list[Message]:
        result = await self.db.execute(
            select(Message).where(Message.session_id == session_id).order_by(Message.created_at)
        )
        return list(result.scalars().all())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/unit/test_repositories.py -v`
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/storage/repositories.py backend/tests/unit/test_repositories.py
git commit -m "feat: Session and Message repositories"
```

---

### Task 6: Services — domain models & errors

**Files:**
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/models.py`
- Test: `backend/tests/unit/test_service_models.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_service_models.py`:
```python
import pytest
from app.services.models import PropertyResult, UniProtEntry, DomainError


def test_property_result_serialization():
    r = PropertyResult(
        sequence="MKL", length=3, molecular_weight=400.0,
        isoelectric_point=7.0, hydrophobicity=0.1,
        embedding_dim=0, embedding_mean=[], confidence=0.0,
    )
    d = r.model_dump()
    assert d["length"] == 3
    assert d["secondary_structure"] is None
    assert d["warnings"] == []


def test_domain_error_is_user_safe():
    e = DomainError(code="BAD_SEQ", message="非法字母 X")
    assert e.user_safe is True
    assert e.code == "BAD_SEQ"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_service_models.py -v`
Expected: ImportError

- [ ] **Step 3: Implement `backend/app/services/__init__.py`** (empty)

- [ ] **Step 4: Implement `backend/app/services/models.py`**

```python
from pydantic import BaseModel, Field


class PropertyResult(BaseModel):
    sequence: str
    length: int
    molecular_weight: float
    isoelectric_point: float
    hydrophobicity: float
    embedding_dim: int
    embedding_mean: list[float]
    secondary_structure: str | None = None
    confidence: float = 0.0
    warnings: list[str] = Field(default_factory=list)


class UniProtEntry(BaseModel):
    uniprot_id: str
    name: str
    organism: str
    sequence: str
    length: int
    function: str | None = None
    keywords: list[str] = Field(default_factory=list)


class DomainError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.user_safe = True


class BackendError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
        self.user_safe = False
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/unit/test_service_models.py -v`
Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add backend/app/services backend/tests/unit/test_service_models.py
git commit -m "feat: domain models PropertyResult/UniProtEntry/DomainError"
```

---

### Task 7: Backends — Protocol + Mock implementation

**Files:**
- Create: `backend/app/backends/__init__.py`
- Create: `backend/app/backends/base.py`
- Create: `backend/app/backends/mock.py`
- Test: `backend/tests/unit/test_mock_backend.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_mock_backend.py`:
```python
import pytest
from app.backends import get_backend
from app.backends.mock import MockBackend


def test_get_backend_returns_mock_by_env(monkeypatch):
    monkeypatch.setenv("PROTEIN_BACKEND", "mock")
    from app.config.settings import Settings
    # invalidate cached settings if any in get_backend impl
    b = get_backend()
    assert isinstance(b, MockBackend)


async def test_mock_backend_embed_returns_zero_vector():
    b = MockBackend()
    emb = await b.embed("MKLVTV")
    assert len(emb) == 1280
    assert all(x == 0.0 for x in emb)


async def test_mock_backend_secondary_structure_matches_length():
    b = MockBackend()
    s = await b.secondary_structure("MKLVTV")
    assert s == "CCCCCC"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_mock_backend.py -v`
Expected: ImportError

- [ ] **Step 3: Implement `backend/app/backends/base.py`**

```python
from typing import Protocol, runtime_checkable


@runtime_checkable
class InferenceBackend(Protocol):
    async def embed(self, sequence: str) -> list[float]: ...
    async def secondary_structure(self, sequence: str) -> str: ...
```

- [ ] **Step 4: Implement `backend/app/backends/mock.py`**

```python
class MockBackend:
    EMBED_DIM = 1280

    async def embed(self, sequence: str) -> list[float]:
        return [0.0] * self.EMBED_DIM

    async def secondary_structure(self, sequence: str) -> str:
        return "C" * len(sequence)
```

- [ ] **Step 5: Implement `backend/app/backends/__init__.py`**

```python
from app.backends.base import InferenceBackend
from app.backends.mock import MockBackend
from app.config.settings import get_settings


def get_backend() -> InferenceBackend:
    name = get_settings().protein_backend
    if name == "mock":
        return MockBackend()
    raise NotImplementedError(f"backend '{name}' not available in Phase 1")
```

- [ ] **Step 6: Run test to verify it passes**

Run: `pytest tests/unit/test_mock_backend.py -v`
Expected: 3 passed

- [ ] **Step 7: Commit**

```bash
git add backend/app/backends backend/tests/unit/test_mock_backend.py
git commit -m "feat: InferenceBackend Protocol and MockBackend"
```

---

### Task 8: Services — protein_service validation

**Files:**
- Create: `backend/app/services/protein_service.py`
- Test: `backend/tests/unit/test_protein_service.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_protein_service.py`:
```python
import pytest
from app.services.protein_service import _validate_and_normalize
from app.services.models import DomainError


def test_validate_uppercases_and_strips():
    seq, warns = _validate_and_normalize(" mkl\nvtv ")
    assert seq == "MKLVTV"
    assert warns == []


def test_validate_rejects_invalid_aa():
    with pytest.raises(DomainError) as exc:
        _validate_and_normalize("MKLXTV")
    assert exc.value.code == "INVALID_AA"


def test_validate_truncates_long_sequence():
    long_seq = "M" * 2000
    seq, warns = _validate_and_normalize(long_seq)
    assert len(seq) == 1024
    assert any("截断" in w for w in warns)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_protein_service.py -v`
Expected: ImportError

- [ ] **Step 3: Implement `backend/app/services/protein_service.py`** (minimal — just validation)

```python
from app.services.models import DomainError

MAX_SEQUENCE_LENGTH = 1024
VALID_AA: frozenset[str] = frozenset("ACDEFGHIKLMNPQRSTVWY")


def _validate_and_normalize(sequence: str) -> tuple[str, list[str]]:
    seq = sequence.upper().strip().replace("\n", "").replace(" ", "")
    warnings: list[str] = []
    invalid = set(seq) - VALID_AA
    if invalid:
        raise DomainError(code="INVALID_AA", message=f"非法氨基酸字母: {sorted(invalid)}")
    if len(seq) > MAX_SEQUENCE_LENGTH:
        seq = seq[:MAX_SEQUENCE_LENGTH]
        warnings.append(f"序列已截断至 {MAX_SEQUENCE_LENGTH}")
    return seq, warnings
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/unit/test_protein_service.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/protein_service.py backend/tests/unit/test_protein_service.py
git commit -m "feat: protein sequence validation and normalization"
```

---

### Task 9: Services — predict_properties (Biopython)

**Files:**
- Modify: `backend/app/services/protein_service.py`
- Test: `backend/tests/unit/test_protein_service.py` (append)

- [ ] **Step 1: Append failing tests**

Add to `backend/tests/unit/test_protein_service.py`:
```python
from app.services.protein_service import predict_properties


async def test_predict_properties_basic():
    r = await predict_properties("MKLVTV")
    assert r.length == 6
    assert r.sequence == "MKLVTV"
    assert r.molecular_weight > 0
    assert r.isoelectric_point > 0
    # MockBackend returns 1280-dim zero vector
    assert r.embedding_dim == 1280
    assert len(r.embedding_mean) == 32
    assert all(x == 0.0 for x in r.embedding_mean)
    assert r.secondary_structure is None  # Phase 1 leaves None
    assert r.warnings == []


async def test_predict_properties_emits_truncation_warning():
    r = await predict_properties("M" * 2000)
    assert r.length == 1024
    assert any("截断" in w for w in r.warnings)


async def test_predict_properties_raises_on_invalid():
    with pytest.raises(DomainError):
        await predict_properties("MKLXTV")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_protein_service.py -v`
Expected: ImportError on `predict_properties`

- [ ] **Step 3: Implement `predict_properties`**

Append to `backend/app/services/protein_service.py`:
```python
from Bio.SeqUtils.ProtParam import ProteinAnalysis

from app.backends import get_backend
from app.services.models import PropertyResult


async def predict_properties(sequence: str) -> PropertyResult:
    seq, warnings = _validate_and_normalize(sequence)
    pa = ProteinAnalysis(seq)
    backend = get_backend()
    emb = await backend.embed(seq)
    return PropertyResult(
        sequence=seq,
        length=len(seq),
        molecular_weight=pa.molecular_weight(),
        isoelectric_point=pa.isoelectric_point(),
        hydrophobicity=pa.gravy(),
        embedding_dim=len(emb),
        embedding_mean=list(emb[:32]),
        secondary_structure=None,  # Phase 2 will populate
        confidence=0.0,
        warnings=warnings,
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/unit/test_protein_service.py -v`
Expected: 6 passed (3 from Task 8 + 3 new)

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/protein_service.py backend/tests/unit/test_protein_service.py
git commit -m "feat: Biopython-based protein property prediction"
```

---

### Task 10: Services — uniprot_service.fetch

**Files:**
- Create: `backend/app/services/uniprot_service.py`
- Test: `backend/tests/unit/test_uniprot_service.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_uniprot_service.py`:
```python
import pytest
import respx
import httpx

from app.services.uniprot_service import fetch
from app.services.models import DomainError


@respx.mock
async def test_fetch_returns_normalized_entry():
    respx.get("https://rest.uniprot.org/uniprotkb/P12345.json").mock(
        return_value=httpx.Response(
            200,
            json={
                "primaryAccession": "P12345",
                "proteinDescription": {"recommendedName": {"fullName": {"value": "Test Protein"}}},
                "organism": {"scientificName": "E. coli"},
                "sequence": {"value": "MKLVTV", "length": 6},
                "comments": [{"commentType": "FUNCTION", "texts": [{"value": "binds X"}]}],
                "keywords": [{"name": "Enzyme"}, {"name": "Catalyst"}],
            },
        )
    )
    entry = await fetch("P12345")
    assert entry.uniprot_id == "P12345"
    assert entry.name == "Test Protein"
    assert entry.organism == "E. coli"
    assert entry.length == 6
    assert "binds X" in (entry.function or "")
    assert "Enzyme" in entry.keywords


@respx.mock
async def test_fetch_404_raises_domain_error():
    respx.get("https://rest.uniprot.org/uniprotkb/BAD.json").mock(return_value=httpx.Response(404))
    with pytest.raises(DomainError) as exc:
        await fetch("BAD")
    assert exc.value.code == "UNIPROT_NOT_FOUND"
```

Note: install `respx` in dev deps. Add to `pyproject.toml` `[project.optional-dependencies] dev`: `"respx>=0.21",` then `pip install -e ".[dev]"`.

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_uniprot_service.py -v`
Expected: ImportError

- [ ] **Step 3: Implement `backend/app/services/uniprot_service.py`**

```python
import httpx

from app.services.models import UniProtEntry, DomainError, BackendError

UNIPROT_URL = "https://rest.uniprot.org/uniprotkb/{id}.json"


async def fetch(uniprot_id: str) -> UniProtEntry:
    url = UNIPROT_URL.format(id=uniprot_id)
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(url)
    if resp.status_code == 404:
        raise DomainError(code="UNIPROT_NOT_FOUND", message=f"UniProt 条目不存在: {uniprot_id}")
    if resp.status_code >= 400:
        raise BackendError(f"UniProt API 错误: {resp.status_code}")

    data = resp.json()
    name = (
        data.get("proteinDescription", {})
        .get("recommendedName", {})
        .get("fullName", {})
        .get("value", "")
    )
    organism = data.get("organism", {}).get("scientificName", "")
    seq = data.get("sequence", {}).get("value", "")
    length = data.get("sequence", {}).get("length", len(seq))
    function = None
    for c in data.get("comments", []):
        if c.get("commentType") == "FUNCTION":
            texts = c.get("texts", [])
            if texts:
                function = "; ".join(t["value"] for t in texts)
                break
    keywords = [k["name"] for k in data.get("keywords", [])]
    return UniProtEntry(
        uniprot_id=data.get("primaryAccession", uniprot_id),
        name=name,
        organism=organism,
        sequence=seq,
        length=length,
        function=function,
        keywords=keywords,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/unit/test_uniprot_service.py -v`
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/uniprot_service.py backend/tests/unit/test_uniprot_service.py backend/pyproject.toml
git commit -m "feat: uniprot_service.fetch with httpx + respx tests"
```

---

### Task 11: Tools — LangChain @tool adapters

**Files:**
- Create: `backend/app/tools/__init__.py`
- Create: `backend/app/tools/protein_properties.py`
- Create: `backend/app/tools/uniprot.py`
- Test: `backend/tests/unit/test_tools.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_tools.py`:
```python
import pytest
import respx
import httpx

from app.tools import TOOLS
from app.tools.protein_properties import predict_protein_properties
from app.tools.uniprot import fetch_uniprot_entry


def test_tools_list_exports_both():
    names = {t.name for t in TOOLS}
    assert names == {"predict_protein_properties", "fetch_uniprot_entry"}


async def test_predict_tool_calls_service():
    result = await predict_protein_properties.ainvoke({"sequence": "MKLVTV"})
    assert result["length"] == 6
    assert "molecular_weight" in result


@respx.mock
async def test_uniprot_tool_calls_service():
    respx.get("https://rest.uniprot.org/uniprotkb/P12345.json").mock(
        return_value=httpx.Response(200, json={
            "primaryAccession": "P12345",
            "proteinDescription": {"recommendedName": {"fullName": {"value": "X"}}},
            "organism": {"scientificName": "Org"},
            "sequence": {"value": "MM", "length": 2},
            "comments": [],
            "keywords": [],
        })
    )
    result = await fetch_uniprot_entry.ainvoke({"uniprot_id": "P12345"})
    assert result["uniprot_id"] == "P12345"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_tools.py -v`
Expected: ImportError

- [ ] **Step 3: Implement `backend/app/tools/protein_properties.py`**

```python
from langchain_core.tools import tool
from app.services import protein_service


@tool
async def predict_protein_properties(sequence: str) -> dict:
    """预测给定氨基酸序列的物理化学性质。

    Args:
        sequence: 单字母氨基酸序列 (如 'MKLVTV...')。仅接受 ACDEFGHIKLMNPQRSTVWY 字母。

    Returns:
        含 length / molecular_weight / isoelectric_point / hydrophobicity 等字段的字典。
    """
    result = await protein_service.predict_properties(sequence)
    return result.model_dump()
```

- [ ] **Step 4: Implement `backend/app/tools/uniprot.py`**

```python
from langchain_core.tools import tool
from app.services import uniprot_service


@tool
async def fetch_uniprot_entry(uniprot_id: str) -> dict:
    """根据 UniProt ID 查询蛋白条目（名称、物种、序列、功能、关键词）。

    Args:
        uniprot_id: UniProt 主登录号，如 'P12345'。
    """
    entry = await uniprot_service.fetch(uniprot_id)
    return entry.model_dump()
```

- [ ] **Step 5: Implement `backend/app/tools/__init__.py`**

```python
from app.tools.protein_properties import predict_protein_properties
from app.tools.uniprot import fetch_uniprot_entry

TOOLS = [predict_protein_properties, fetch_uniprot_entry]
```

- [ ] **Step 6: Run test to verify it passes**

Run: `pytest tests/unit/test_tools.py -v`
Expected: 3 passed

- [ ] **Step 7: Commit**

```bash
git add backend/app/tools backend/tests/unit/test_tools.py
git commit -m "feat: LangChain @tool adapters for protein and uniprot services"
```

---

### Task 12: Agent — LLM factory

**Files:**
- Create: `backend/app/agent/__init__.py`
- Create: `backend/app/agent/llm.py`
- Test: `backend/tests/unit/test_llm_factory.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_llm_factory.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_llm_factory.py -v`
Expected: ImportError

- [ ] **Step 3: Implement `backend/app/agent/__init__.py`** (empty)

- [ ] **Step 4: Implement `backend/app/agent/llm.py`**

```python
from langchain_core.language_models import BaseChatModel
from app.config.settings import get_settings


def _create(provider: str, model: str, api_key: str) -> BaseChatModel:
    if provider == "deepseek":
        from langchain_deepseek import ChatDeepSeek
        return ChatDeepSeek(model=model, api_key=api_key, temperature=0.2)
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=model, api_key=api_key, temperature=0.2)
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=model, api_key=api_key, temperature=0.2)
    raise ValueError(f"unknown LLM provider: {provider}")


def get_llm() -> BaseChatModel:
    s = get_settings()
    return _create(s.llm_provider, s.llm_model, s.llm_api_key)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/unit/test_llm_factory.py -v`
Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add backend/app/agent backend/tests/unit/test_llm_factory.py
git commit -m "feat: LLM factory supporting deepseek/openai/anthropic"
```

---

### Task 13: Agent — State and graph

**Files:**
- Create: `backend/app/agent/state.py`
- Create: `backend/app/agent/nodes.py`
- Create: `backend/app/agent/graph.py`
- Test: `backend/tests/integration/__init__.py` (empty)
- Test: `backend/tests/integration/test_agent_loop.py`

- [ ] **Step 1: Write the failing integration test**

`backend/tests/integration/test_agent_loop.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_agent_loop.py -v`
Expected: ImportError on `app.agent.graph`

- [ ] **Step 3: Implement `backend/app/agent/state.py`**

```python
from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
```

- [ ] **Step 4: Implement `backend/app/agent/nodes.py`**

```python
from langchain_core.language_models import BaseChatModel
from app.agent.state import AgentState
from app.tools import TOOLS


def make_llm_node(llm: BaseChatModel):
    bound = llm.bind_tools(TOOLS)

    async def llm_node(state: AgentState) -> dict:
        response = await bound.ainvoke(state["messages"])
        return {"messages": [response]}

    return llm_node


def route_tools(state: AgentState) -> str:
    last = state["messages"][-1]
    if getattr(last, "tool_calls", None):
        return "tools"
    return "end"
```

- [ ] **Step 5: Implement `backend/app/agent/graph.py`**

```python
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from app.agent.state import AgentState
from app.agent.nodes import make_llm_node, route_tools
from app.agent.llm import get_llm
from app.tools import TOOLS


def build_graph(checkpointer, llm=None):
    llm = llm or get_llm()
    g = StateGraph(AgentState)
    g.add_node("llm", make_llm_node(llm))
    g.add_node("tools", ToolNode(TOOLS))
    g.set_entry_point("llm")
    g.add_conditional_edges("llm", route_tools, {"tools": "tools", "end": END})
    g.add_edge("tools", "llm")
    return g.compile(checkpointer=checkpointer)
```

- [ ] **Step 6: Run test to verify it passes**

Run: `pytest tests/integration/test_agent_loop.py -v`
Expected: 1 passed

- [ ] **Step 7: Commit**

```bash
git add backend/app/agent backend/tests/integration/
git commit -m "feat: LangGraph agent loop with tool routing"
```

---

### Task 14: Agent — SSE event adapter

**Files:**
- Create: `backend/app/agent/events.py`
- Test: `backend/tests/unit/test_sse_encoder.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/unit/test_sse_encoder.py`:
```python
from app.agent.events import encode_sse, ServerEvent


def test_encode_sse_token():
    raw = encode_sse({"type": "token", "content": "hi"})
    assert raw.startswith("data: ")
    assert raw.endswith("\n\n")
    assert '"type":"token"' in raw or '"type": "token"' in raw


def test_encode_sse_handles_unicode():
    raw = encode_sse({"type": "token", "content": "你好"})
    assert "你好" in raw
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_sse_encoder.py -v`
Expected: ImportError

- [ ] **Step 3: Implement `backend/app/agent/events.py`**

```python
import json
from typing import TypedDict, Literal, Any


class ServerEvent(TypedDict, total=False):
    type: Literal["token", "tool_call", "tool_result", "message_done", "error", "done"]
    content: str
    id: str
    name: str
    args: dict[str, Any]
    result: dict[str, Any]
    error: str
    message: str


def encode_sse(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/unit/test_sse_encoder.py -v`
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/agent/events.py backend/tests/unit/test_sse_encoder.py
git commit -m "feat: SSE event encoder for streaming"
```

---

### Task 15: Agent — Streaming runner with sink

**Files:**
- Modify: `backend/app/agent/graph.py` (add `stream_chat` runner)
- Test: `backend/tests/integration/test_agent_loop.py` (append streaming case)

The streaming runner: (a) runs the graph, (b) emits SSE events as messages produce, (c) at end, persists all new business messages (user/assistant/tool) into DB via repositories — the single-write "sink" path.

- [ ] **Step 1: Append failing test**

Add to `backend/tests/integration/test_agent_loop.py`:
```python
from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.storage.models import Base
from app.storage.repositories import SessionRepository, MessageRepository
from app.agent.graph import build_graph, stream_chat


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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_agent_loop.py -v`
Expected: ImportError on `stream_chat`

- [ ] **Step 3: Append `stream_chat` to `backend/app/agent/graph.py`**

```python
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
    # 1. persist user message immediately
    await message_repo.append(session_id=session_id, role="user", content=user_message)

    initial = {"messages": [HumanMessage(content=user_message)]}
    config = {"configurable": {"thread_id": session_id}}

    new_messages: list = []
    async for event in graph.astream_events(initial, config=config, version="v2"):
        kind = event["event"]
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            if chunk.content:
                yield {"type": "token", "content": chunk.content}
        elif kind == "on_chat_model_end":
            msg = event["data"]["output"]
            new_messages.append(msg)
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

    # 2. sink: persist all new messages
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
            )
        elif isinstance(m, ToolMessage):
            content = m.content if isinstance(m.content, str) else json.dumps(m.content, ensure_ascii=False)
            await message_repo.append(
                session_id=session_id,
                role="tool",
                content=content,
                tool_call_id=m.tool_call_id,
            )

    yield {"type": "done"}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/integration/test_agent_loop.py -v`
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/agent/graph.py backend/tests/integration/test_agent_loop.py
git commit -m "feat: stream_chat with SSE events and message persistence sink"
```

---

### Task 16: API — schemas + chat SSE endpoint

**Files:**
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/schemas.py`
- Create: `backend/app/api/chat.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/integration/test_chat_api.py`

- [ ] **Step 1: Write the failing integration test**

`backend/tests/integration/test_chat_api.py`:
```python
import json
import pytest
from httpx import AsyncClient, ASGITransport
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from app.main import create_app
from app.agent import llm as llm_module


@pytest.fixture
async def client(monkeypatch):
    # Override LLM with fake before app boot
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
    # create session first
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_chat_api.py -v`
Expected: ImportError

- [ ] **Step 3: Implement `backend/app/api/__init__.py`** (empty)

- [ ] **Step 4: Implement `backend/app/api/schemas.py`**

```python
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1)
    message: str = Field(min_length=1)


class SessionOut(BaseModel):
    id: str
    title: str


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    tool_calls: list[dict] | None = None
    tool_call_id: str | None = None
```

- [ ] **Step 5: Implement `backend/app/api/chat.py`**

```python
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ChatRequest
from app.storage.db import get_session_maker
from app.storage.repositories import SessionRepository, MessageRepository
from app.agent.graph import build_graph, stream_chat
from app.agent.events import encode_sse

router = APIRouter()


async def _get_db() -> AsyncSession:
    maker = get_session_maker()
    async with maker() as s:
        yield s


def _get_graph(request):
    return request.app.state.graph


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest, request, db: AsyncSession = Depends(_get_db)):
    srepo = SessionRepository(db)
    sess = await srepo.get(req.session_id)
    if not sess:
        raise HTTPException(404, "session not found")
    mrepo = MessageRepository(db)
    graph = _get_graph(request)

    async def event_gen():
        try:
            async for ev in stream_chat(
                graph=graph, session_id=req.session_id,
                user_message=req.message, message_repo=mrepo,
            ):
                yield encode_sse(ev)
            await db.commit()
        except Exception as exc:
            yield encode_sse({"type": "error", "message": str(exc)})

    return StreamingResponse(event_gen(), media_type="text/event-stream")
```

Note: FastAPI signature update — use explicit `Request`:
```python
from fastapi import Request

@router.post("/chat/stream")
async def chat_stream(req: ChatRequest, request: Request, db: AsyncSession = Depends(_get_db)):
    ...
```

- [ ] **Step 6: Rewrite `backend/app/main.py`**

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.config.settings import get_settings
from app.agent.graph import build_graph


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    db_path = settings.sqlite_path if settings.sqlite_path != ":memory:" else ":memory:"
    async with AsyncSqliteSaver.from_conn_string(db_path) as cp:
        app.state.graph = build_graph(checkpointer=cp)
        yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Protein Agent", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    from app.api.chat import router as chat_router
    from app.api.sessions import router as sessions_router
    from app.api.health import router as health_router
    app.include_router(chat_router, prefix="/api")
    app.include_router(sessions_router, prefix="/api")
    app.include_router(health_router, prefix="/api")
    return app


app = create_app()
```

- [ ] **Step 7: Run test (will fail until Task 17 health/sessions routers exist)**

Run: `pytest tests/integration/test_chat_api.py -v`
Expected: ImportError on sessions/health routers — that's expected; finish in Task 17.

- [ ] **Step 8: Commit (test not yet passing — flag in commit msg)**

```bash
git add backend/app/api backend/app/main.py backend/tests/integration/test_chat_api.py
git commit -m "feat: chat SSE endpoint and app factory (sessions router pending)"
```

---

### Task 17: API — sessions + health routers

**Files:**
- Create: `backend/app/api/sessions.py`
- Create: `backend/app/api/health.py`

- [ ] **Step 1: Implement `backend/app/api/health.py`**

```python
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 2: Implement `backend/app/api/sessions.py`**

```python
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import SessionOut, MessageOut
from app.storage.db import get_session_maker
from app.storage.repositories import SessionRepository, MessageRepository

router = APIRouter()


async def _get_db() -> AsyncSession:
    maker = get_session_maker()
    async with maker() as s:
        yield s


@router.post("/sessions", response_model=SessionOut)
async def create_session(db: AsyncSession = Depends(_get_db)) -> SessionOut:
    repo = SessionRepository(db)
    s = await repo.create()
    await db.commit()
    return SessionOut(id=s.id, title=s.title)


@router.get("/sessions", response_model=list[SessionOut])
async def list_sessions(db: AsyncSession = Depends(_get_db)) -> list[SessionOut]:
    repo = SessionRepository(db)
    rows = await repo.list_all()
    return [SessionOut(id=r.id, title=r.title) for r in rows]


@router.get("/sessions/{session_id}/messages", response_model=list[MessageOut])
async def list_messages(session_id: str, db: AsyncSession = Depends(_get_db)) -> list[MessageOut]:
    srepo = SessionRepository(db)
    if not await srepo.get(session_id):
        raise HTTPException(404, "session not found")
    mrepo = MessageRepository(db)
    msgs = await mrepo.list_by_session(session_id)
    return [
        MessageOut(
            id=m.id,
            role=m.role,
            content=m.content,
            tool_calls=json.loads(m.tool_calls) if m.tool_calls else None,
            tool_call_id=m.tool_call_id,
        )
        for m in msgs
    ]
```

- [ ] **Step 3: Run all backend tests**

Run: `cd backend && pytest -v`
Expected: all green (unit + integration). If `test_chat_api.py` still uses in-memory SQLite with file-based AsyncSqliteSaver, set `SQLITE_PATH=:memory:` in `conftest.py` and ensure AsyncSqliteSaver handles it; if not, point both to a `tmp_path` file fixture (modify conftest accordingly).

If you need a tmp-path fixture, add to `backend/tests/conftest.py`:
```python
import pytest, tempfile, os, pathlib

@pytest.fixture(autouse=True)
def _tmp_db(monkeypatch, tmp_path):
    db_file = tmp_path / "test.db"
    monkeypatch.setenv("SQLITE_PATH", str(db_file))
    # Run alembic upgrade head equivalent by creating tables directly:
    import asyncio
    from sqlalchemy.ext.asyncio import create_async_engine
    from app.storage.models import Base
    async def _init():
        eng = create_async_engine(f"sqlite+aiosqlite:///{db_file}")
        async with eng.begin() as c:
            await c.run_sync(Base.metadata.create_all)
        await eng.dispose()
    asyncio.run(_init())
    # reset module-level engine cache
    import app.storage.db as db_mod
    db_mod._engine = None
    db_mod._maker = None
    yield
```

- [ ] **Step 4: Smoke test end-to-end manually**

Run two terminals:
1. `cd backend && uvicorn app.main:app --port 8000`
2. `curl -X POST http://localhost:8000/api/sessions` → get `{"id":"...","title":"新对话"}`

(LLM call will fail without real API key — that's fine, frontend tests catch the rest.)

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/sessions.py backend/app/api/health.py backend/tests/conftest.py
git commit -m "feat: sessions and health API routers"
```

---

### Task 18: Frontend skeleton

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/tailwind.config.ts`
- Create: `frontend/postcss.config.js`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/index.css`
- Create: `frontend/.gitignore`

- [ ] **Step 1: Bootstrap with Vite**

Run: `cd D:\code\protein_agent && npm create vite@latest frontend -- --template react-ts`
Then: `cd frontend && npm install`

- [ ] **Step 2: Install runtime deps**

Run: `npm install zustand react-router-dom react-markdown remark-gfm clsx tailwind-merge`
Run: `npm install -D tailwindcss postcss autoprefixer @types/react @types/react-dom`
Run: `npx tailwindcss init -p`

- [ ] **Step 3: Configure Tailwind**

`frontend/tailwind.config.ts`:
```typescript
import type { Config } from "tailwindcss";
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: { extend: {} },
  plugins: [],
} satisfies Config;
```

`frontend/src/index.css`:
```css
@tailwind base;
@tailwind components;
@tailwind utilities;

html, body, #root { height: 100%; }
body { font-family: ui-sans-serif, system-ui; }
```

- [ ] **Step 4: Configure Vite proxy**

`frontend/vite.config.ts`:
```typescript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://localhost:8000",
    },
  },
});
```

- [ ] **Step 5: Minimal `src/App.tsx`**

```tsx
export default function App() {
  return <div className="p-4">Protein Agent — boot OK</div>;
}
```

Ensure `src/main.tsx` imports `./index.css`.

- [ ] **Step 6: Smoke test**

Run: `npm run dev` → open http://localhost:5173 → expect "Protein Agent — boot OK".

- [ ] **Step 7: Commit**

```bash
git add frontend/
git commit -m "chore: frontend skeleton with Vite/React/TS/Tailwind"
```

---

### Task 19: Frontend types + API client

**Files:**
- Create: `frontend/src/types/events.ts`
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/api/chatStream.ts`

- [ ] **Step 1: Create `frontend/src/types/events.ts`**

```typescript
export type ServerEvent =
  | { type: "token"; content: string }
  | { type: "tool_call"; id: string; name: string; args: Record<string, unknown> }
  | { type: "tool_result"; id: string; result: Record<string, unknown>; error?: string }
  | { type: "message_done" }
  | { type: "error"; message: string }
  | { type: "done" };

export type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  toolCalls?: { id: string; name: string; args: Record<string, unknown> }[];
  toolCallId?: string;
  toolResult?: Record<string, unknown>;
};

export type SessionSummary = { id: string; title: string };
```

- [ ] **Step 2: Create `frontend/src/api/client.ts`**

```typescript
const BASE = "";  // proxied via vite dev server

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json() as Promise<T>;
}
```

- [ ] **Step 3: Create `frontend/src/api/chatStream.ts`**

```typescript
import type { ServerEvent } from "../types/events";

export async function* streamChat(
  sessionId: string,
  message: string,
): AsyncGenerator<ServerEvent> {
  const res = await fetch("/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  if (!res.ok || !res.body) throw new Error(`chat stream failed: ${res.status}`);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (line.startsWith("data: ")) {
        const payload = line.slice(6).trim();
        if (payload) yield JSON.parse(payload) as ServerEvent;
      }
    }
  }
}
```

- [ ] **Step 4: TypeScript check**

Run: `npm run build` (in frontend)
Expected: no TS errors.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/types frontend/src/api
git commit -m "feat: frontend types and SSE chat stream client"
```

---

### Task 20: Frontend store (Zustand)

**Files:**
- Create: `frontend/src/stores/chatStore.ts`

- [ ] **Step 1: Create `frontend/src/stores/chatStore.ts`**

```typescript
import { create } from "zustand";
import { api } from "../api/client";
import { streamChat } from "../api/chatStream";
import type { ChatMessage, SessionSummary } from "../types/events";

type RawMessage = {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  tool_calls?: { id: string; name: string; args: Record<string, unknown> }[] | null;
  tool_call_id?: string | null;
};

type State = {
  sessionId: string | null;
  sessions: SessionSummary[];
  messages: ChatMessage[];
  isStreaming: boolean;
  initSession: () => Promise<void>;
  loadSessions: () => Promise<void>;
  selectSession: (id: string) => Promise<void>;
  send: (text: string) => Promise<void>;
};

export const useChatStore = create<State>((set, get) => ({
  sessionId: null,
  sessions: [],
  messages: [],
  isStreaming: false,

  async loadSessions() {
    const sessions = await api<SessionSummary[]>("/api/sessions");
    set({ sessions });
  },

  async initSession() {
    const s = await api<SessionSummary>("/api/sessions", { method: "POST" });
    set({ sessionId: s.id, messages: [] });
    await get().loadSessions();
  },

  async selectSession(id) {
    const msgs = await api<RawMessage[]>(`/api/sessions/${id}/messages`);
    const mapped: ChatMessage[] = msgs.map((m) => ({
      id: m.id,
      role: m.role,
      content: m.content,
      toolCalls: m.tool_calls ?? undefined,
      toolCallId: m.tool_call_id ?? undefined,
    }));
    set({ sessionId: id, messages: mapped });
  },

  async send(text) {
    const sid = get().sessionId;
    if (!sid) throw new Error("no session");
    const userMsg: ChatMessage = { id: crypto.randomUUID(), role: "user", content: text };
    set((s) => ({ messages: [...s.messages, userMsg], isStreaming: true }));

    let assistant: ChatMessage = { id: crypto.randomUUID(), role: "assistant", content: "" };
    set((s) => ({ messages: [...s.messages, assistant] }));

    try {
      for await (const ev of streamChat(sid, text)) {
        if (ev.type === "token") {
          assistant = { ...assistant, content: assistant.content + ev.content };
          set((s) => ({
            messages: s.messages.map((m) => (m.id === assistant.id ? assistant : m)),
          }));
        } else if (ev.type === "tool_call") {
          assistant = {
            ...assistant,
            toolCalls: [...(assistant.toolCalls ?? []), { id: ev.id, name: ev.name, args: ev.args }],
          };
          set((s) => ({
            messages: s.messages.map((m) => (m.id === assistant.id ? assistant : m)),
          }));
        } else if (ev.type === "tool_result") {
          const tool: ChatMessage = {
            id: crypto.randomUUID(),
            role: "tool",
            content: JSON.stringify(ev.result),
            toolCallId: ev.id,
            toolResult: ev.result,
          };
          set((s) => ({ messages: [...s.messages, tool] }));
          // start a fresh assistant slot for the next round
          assistant = { id: crypto.randomUUID(), role: "assistant", content: "" };
          set((s) => ({ messages: [...s.messages, assistant] }));
        } else if (ev.type === "error") {
          assistant = { ...assistant, content: assistant.content + `\n\n[错误: ${ev.message}]` };
          set((s) => ({
            messages: s.messages.map((m) => (m.id === assistant.id ? assistant : m)),
          }));
        }
      }
    } finally {
      set({ isStreaming: false });
    }
  },
}));
```

- [ ] **Step 2: Type-check**

Run: `npm run build`
Expected: no TS errors.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/stores
git commit -m "feat: Zustand chat store with SSE consumption"
```

---

### Task 21: Frontend — message components

**Files:**
- Create: `frontend/src/lib/utils.ts`
- Create: `frontend/src/components/chat/MessageBubble.tsx`
- Create: `frontend/src/components/chat/ToolCallCard.tsx`
- Create: `frontend/src/components/chat/ToolResultCard.tsx`
- Create: `frontend/src/components/chat/MessageList.tsx`

- [ ] **Step 1: Create `frontend/src/lib/utils.ts`**

```typescript
import clsx, { ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
```

- [ ] **Step 2: Create `frontend/src/components/chat/ToolCallCard.tsx`**

```tsx
type Props = { name: string; args: Record<string, unknown> };

export function ToolCallCard({ name, args }: Props) {
  return (
    <div className="border rounded-lg p-3 my-2 bg-blue-50 text-sm">
      <div className="font-medium text-blue-900">🔧 调用工具: {name}</div>
      <pre className="text-xs text-blue-800 mt-1 whitespace-pre-wrap break-all">
        {JSON.stringify(args, null, 2)}
      </pre>
    </div>
  );
}
```

- [ ] **Step 3: Create `frontend/src/components/chat/ToolResultCard.tsx`**

```tsx
type Props = { result: Record<string, unknown> };

function isPropertyResult(r: Record<string, unknown>): boolean {
  return "length" in r && "molecular_weight" in r;
}

export function ToolResultCard({ result }: Props) {
  if (isPropertyResult(result)) {
    return (
      <div className="border rounded-lg p-3 my-2 bg-green-50 text-sm">
        <div className="font-medium text-green-900 mb-2">🧬 蛋白性质</div>
        <div className="grid grid-cols-2 gap-1 text-green-800">
          <div>长度</div><div>{String(result.length)}</div>
          <div>分子量 (Da)</div><div>{Number(result.molecular_weight).toFixed(1)}</div>
          <div>等电点 (pI)</div><div>{Number(result.isoelectric_point).toFixed(2)}</div>
          <div>疏水性 (GRAVY)</div><div>{Number(result.hydrophobicity).toFixed(3)}</div>
        </div>
        {Array.isArray(result.warnings) && (result.warnings as string[]).length > 0 && (
          <div className="mt-2 text-amber-700 text-xs">⚠ {(result.warnings as string[]).join("; ")}</div>
        )}
      </div>
    );
  }
  return (
    <div className="border rounded-lg p-3 my-2 bg-gray-50 text-xs">
      <pre className="whitespace-pre-wrap break-all">{JSON.stringify(result, null, 2)}</pre>
    </div>
  );
}
```

- [ ] **Step 4: Create `frontend/src/components/chat/MessageBubble.tsx`**

```tsx
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { ChatMessage } from "../../types/events";
import { ToolCallCard } from "./ToolCallCard";
import { ToolResultCard } from "./ToolResultCard";
import { cn } from "../../lib/utils";

export function MessageBubble({ message }: { message: ChatMessage }) {
  if (message.role === "tool") {
    return message.toolResult ? <ToolResultCard result={message.toolResult} /> : null;
  }
  const isUser = message.role === "user";
  return (
    <div className={cn("my-3 flex", isUser ? "justify-end" : "justify-start")}>
      <div className={cn(
        "max-w-2xl rounded-lg px-3 py-2",
        isUser ? "bg-blue-600 text-white" : "bg-gray-100 text-gray-900",
      )}>
        {message.content && (
          <div className="prose prose-sm max-w-none">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
          </div>
        )}
        {message.toolCalls?.map((tc) => (
          <ToolCallCard key={tc.id} name={tc.name} args={tc.args} />
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Create `frontend/src/components/chat/MessageList.tsx`**

```tsx
import { useEffect, useRef } from "react";
import { useChatStore } from "../../stores/chatStore";
import { MessageBubble } from "./MessageBubble";

export function MessageList() {
  const messages = useChatStore((s) => s.messages);
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  return (
    <div className="flex-1 overflow-y-auto px-4">
      {messages.map((m) => (
        <MessageBubble key={m.id} message={m} />
      ))}
      <div ref={endRef} />
    </div>
  );
}
```

- [ ] **Step 6: Type-check**

Run: `npm run build`
Expected: no TS errors.

- [ ] **Step 7: Commit**

```bash
git add frontend/src/lib frontend/src/components/chat
git commit -m "feat: message list and bubble components"
```

---

### Task 22: Frontend — ChatInput

**Files:**
- Create: `frontend/src/components/input/ChatInput.tsx`

- [ ] **Step 1: Create `frontend/src/components/input/ChatInput.tsx`**

```tsx
import { useState } from "react";
import { useChatStore } from "../../stores/chatStore";

export function ChatInput() {
  const [text, setText] = useState("");
  const send = useChatStore((s) => s.send);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const sessionId = useChatStore((s) => s.sessionId);

  const onSend = async () => {
    if (!text.trim() || isStreaming || !sessionId) return;
    const t = text.trim();
    setText("");
    await send(t);
  };

  return (
    <div className="border-t p-3 flex gap-2">
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            void onSend();
          }
        }}
        placeholder="试试: 预测序列 MKLVTV 的性质,或查询 UniProt P12345"
        rows={2}
        className="flex-1 border rounded px-3 py-2 resize-none"
        disabled={isStreaming || !sessionId}
      />
      <button
        onClick={onSend}
        disabled={isStreaming || !text.trim() || !sessionId}
        className="px-4 py-2 bg-blue-600 text-white rounded disabled:bg-gray-300"
      >
        {isStreaming ? "进行中..." : "发送"}
      </button>
    </div>
  );
}
```

- [ ] **Step 2: Type-check**

Run: `npm run build`
Expected: no errors.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/input
git commit -m "feat: ChatInput with Enter-to-send"
```

---

### Task 23: Frontend — AppShell + ChatPage

**Files:**
- Create: `frontend/src/components/layout/AppShell.tsx`
- Create: `frontend/src/components/chat/ChatPanel.tsx`
- Create: `frontend/src/pages/ChatPage.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: Create `frontend/src/components/chat/ChatPanel.tsx`**

```tsx
import { MessageList } from "./MessageList";
import { ChatInput } from "../input/ChatInput";

export function ChatPanel() {
  return (
    <div className="flex flex-col h-full">
      <MessageList />
      <ChatInput />
    </div>
  );
}
```

- [ ] **Step 2: Create `frontend/src/components/layout/AppShell.tsx`**

```tsx
import { useEffect } from "react";
import { useChatStore } from "../../stores/chatStore";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { sessions, sessionId, loadSessions, selectSession, initSession } = useChatStore();

  useEffect(() => {
    loadSessions().then(() => {
      if (!useChatStore.getState().sessionId) void initSession();
    });
  }, [loadSessions, initSession]);

  return (
    <div className="flex h-screen">
      <aside className="w-64 border-r bg-gray-50 flex flex-col">
        <div className="p-3 border-b flex items-center justify-between">
          <h2 className="font-semibold">对话</h2>
          <button onClick={() => initSession()} className="text-sm px-2 py-1 border rounded">
            + 新建
          </button>
        </div>
        <div className="flex-1 overflow-y-auto">
          {sessions.map((s) => (
            <button
              key={s.id}
              onClick={() => selectSession(s.id)}
              className={`w-full text-left px-3 py-2 text-sm hover:bg-gray-100 ${
                s.id === sessionId ? "bg-blue-50 text-blue-700" : ""
              }`}
            >
              {s.title}
            </button>
          ))}
        </div>
      </aside>
      <main className="flex-1 flex flex-col">{children}</main>
    </div>
  );
}
```

- [ ] **Step 3: Create `frontend/src/pages/ChatPage.tsx`**

```tsx
import { AppShell } from "../components/layout/AppShell";
import { ChatPanel } from "../components/chat/ChatPanel";

export function ChatPage() {
  return (
    <AppShell>
      <ChatPanel />
    </AppShell>
  );
}
```

- [ ] **Step 4: Rewrite `frontend/src/App.tsx`**

```tsx
import { ChatPage } from "./pages/ChatPage";
export default function App() {
  return <ChatPage />;
}
```

- [ ] **Step 5: Manual smoke**

Run: backend `uvicorn app.main:app --reload --port 8000` + frontend `npm run dev`.
Open http://localhost:5173:
- See new session auto-created in sidebar
- Type a message → sends → SSE events stream into UI
(If no real LLM key, expect an error event in the UI — fine, structural flow is verified.)

- [ ] **Step 6: Commit**

```bash
git add frontend/src
git commit -m "feat: AppShell + ChatPage wiring full chat UI"
```

---

### Task 24: README + dev-startup docs

**Files:**
- Create: `README.md` (root)

- [ ] **Step 1: Write `D:\code\protein_agent\README.md`**

````markdown
# Protein Agent

对话式蛋白质工程平台 MVP — Phase 1 (mock backend + Biopython).

## Quick start

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -e ".[dev]"
copy .env.example .env          # 填入 LLM_API_KEY (DeepSeek 等)
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Test

```bash
cd backend && pytest -v
cd frontend && npm run build
```

## Configuration

See `backend/.env.example`. Phase 1 supports `PROTEIN_BACKEND=mock` only.
````

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: top-level README with quickstart"
```

---

### Task 25: Integration test — full chat API loop

The earlier `test_chat_api.py` covers this; verify it passes after the conftest tmp_db fixture from Task 17 is in place.

- [ ] **Step 1: Run full test suite**

Run: `cd backend && pytest -v`
Expected: all green.

- [ ] **Step 2: If anything red**

Read the error, fix the corresponding module. Common pitfalls:
- AsyncSqliteSaver lifespan vs request DB engine conflict — make sure both point to the same `SQLITE_PATH`
- Pydantic v2 vs v1 schema differences in tool function signature reflection (LangChain auto-derives from annotations; use plain `str` types)

- [ ] **Step 3: Commit any fixes**

```bash
git add backend/
git commit -m "fix: integration test stabilization"
```

---

### Task 26: Playwright E2E

**Files:**
- Create: `frontend/playwright.config.ts`
- Create: `frontend/tests/e2e/chat-flow.spec.ts`
- Modify: `frontend/package.json` (add `@playwright/test` dev dep)

- [ ] **Step 1: Install Playwright**

Run: `cd frontend && npm install -D @playwright/test && npx playwright install chromium`

- [ ] **Step 2: Create `frontend/playwright.config.ts`**

```typescript
import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/e2e",
  use: { baseURL: "http://localhost:5173", trace: "retain-on-failure" },
  webServer: [
    {
      command: "cd ../backend && uvicorn app.main:app --port 8000",
      port: 8000,
      reuseExistingServer: true,
    },
    {
      command: "npm run dev",
      port: 5173,
      reuseExistingServer: true,
    },
  ],
});
```

Note: backend must be running with **fake LLM**. Add a helper env or run backend with a mock LLM via a special env flag — for MVP, simplest approach: gate the LLM factory:

In `backend/app/agent/llm.py`, add:
```python
def get_llm():
    s = get_settings()
    if s.llm_provider == "fake":
        from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
        from langchain_core.messages import AIMessage
        return FakeMessagesListChatModel(responses=[
            AIMessage(content="", tool_calls=[{
                "id": "c1", "name": "predict_protein_properties", "args": {"sequence": "MKLVTV"},
            }]),
            AIMessage(content="蛋白长度 6,分子量 ~702 Da。"),
        ])
    return _create(s.llm_provider, s.llm_model, s.llm_api_key)
```

And extend `Settings.llm_provider: Literal["deepseek", "openai", "anthropic", "fake"]`.

Set `LLM_PROVIDER=fake` in the E2E env (via Playwright command: `cross-env LLM_PROVIDER=fake uvicorn ...` — install `cross-env` if needed, or use shell-specific syntax for Windows: `set LLM_PROVIDER=fake && uvicorn ...`).

Simpler Windows-friendly Playwright config command:
```typescript
command: 'powershell -Command "$env:LLM_PROVIDER=\'fake\'; $env:LLM_API_KEY=\'x\'; cd ../backend; uvicorn app.main:app --port 8000"',
```

- [ ] **Step 3: Create `frontend/tests/e2e/chat-flow.spec.ts`**

```typescript
import { test, expect } from "@playwright/test";

test("first conversation: send message, see tool call and result", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByPlaceholder(/预测序列/)).toBeVisible({ timeout: 10000 });
  await page.getByPlaceholder(/预测序列/).fill("预测 MKLVTV");
  await page.keyboard.press("Enter");
  await expect(page.getByText(/调用工具/)).toBeVisible({ timeout: 15000 });
  await expect(page.getByText(/蛋白性质/)).toBeVisible({ timeout: 15000 });
  await expect(page.getByText(/长度/)).toBeVisible();
});

test("reload preserves session and messages", async ({ page }) => {
  await page.goto("/");
  await page.getByPlaceholder(/预测序列/).fill("预测 MKLVTV");
  await page.keyboard.press("Enter");
  await expect(page.getByText(/蛋白性质/)).toBeVisible({ timeout: 15000 });

  await page.reload();
  // sidebar should still list this session; click first session
  await expect(page.locator("aside button").nth(1)).toBeVisible();
  await page.locator("aside button").nth(1).click();
  await expect(page.getByText(/蛋白性质/)).toBeVisible();
});
```

- [ ] **Step 4: Add npm script**

In `frontend/package.json`, add to `scripts`:
```json
"e2e": "playwright test"
```

- [ ] **Step 5: Run E2E**

Run: `cd frontend && npm run e2e`
Expected: 2 passed.

- [ ] **Step 6: Commit**

```bash
git add frontend/playwright.config.ts frontend/tests frontend/package.json backend/app/agent/llm.py backend/app/config/settings.py
git commit -m "test: Playwright E2E for full chat flow"
```

---

## Done

After all 26 tasks pass:
- Backend: ~50 unit + integration tests green
- Frontend: TypeScript build green
- E2E: 2 Playwright tests green
- Manual: dev server end-to-end conversation works with `LLM_PROVIDER=fake` or real DeepSeek
- Phase 2 (HF Inference for real ESM) and Phase 3 (local GPU) are separate plans
