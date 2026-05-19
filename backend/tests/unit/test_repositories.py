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
