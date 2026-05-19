import pytest
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload

from app.storage.models import Base, Session, Message


@pytest.fixture
async def session_maker():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _fk_on(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    return async_sessionmaker(engine, expire_on_commit=False)


async def test_session_relationship_loads_messages(session_maker):
    async with session_maker() as db:
        s = Session(id="s1", title="t")
        s.messages.append(Message(id="m1", session_id="s1", role="user", content="hi"))
        db.add(s)
        await db.commit()

        loaded = (
            await db.execute(
                select(Session)
                .options(selectinload(Session.messages))
                .where(Session.id == "s1")
            )
        ).scalar_one()
        assert loaded.title == "t"
        assert len(loaded.messages) == 1
        assert loaded.messages[0].content == "hi"
        assert loaded.messages[0].role == "user"


async def test_cascade_delete_removes_messages(session_maker):
    async with session_maker() as db:
        s = Session(id="s2", title="t2")
        s.messages.append(Message(id="m2", session_id="s2", role="user", content="bye"))
        db.add(s)
        await db.commit()

        await db.delete(s)
        await db.commit()

        remaining = (
            await db.execute(select(Message).where(Message.session_id == "s2"))
        ).scalars().all()
        assert remaining == []
