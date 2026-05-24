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


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(session_id: str, db: AsyncSession = Depends(_get_db)) -> None:
    repo = SessionRepository(db)
    sess = await repo.get(session_id)
    if not sess:
        raise HTTPException(404, "session not found")
    await db.delete(sess)
    await db.commit()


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
            reasoning=m.reasoning,
            plan=json.loads(m.plan) if m.plan else None,
        )
        for m in msgs
    ]
