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
