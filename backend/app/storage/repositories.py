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
        reasoning: str | None = None,
        plan: dict | None = None,
    ) -> Message:
        m = Message(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role=role,
            content=content,
            tool_calls=json.dumps(tool_calls) if tool_calls else None,
            tool_call_id=tool_call_id,
            reasoning=reasoning,
            plan=json.dumps(plan, ensure_ascii=False) if plan else None,
        )
        self.db.add(m)
        await self.db.flush()
        return m

    async def list_by_session(self, session_id: str) -> list[Message]:
        result = await self.db.execute(
            select(Message).where(Message.session_id == session_id).order_by(Message.created_at)
        )
        return list(result.scalars().all())
