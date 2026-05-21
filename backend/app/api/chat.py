from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ChatRequest
from app.storage.db import get_session_maker
from app.storage.repositories import SessionRepository, MessageRepository
from app.agent.graph import stream_chat
from app.agent.events import encode_sse

router = APIRouter()


async def _get_db() -> AsyncSession:
    maker = get_session_maker()
    async with maker() as s:
        yield s


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest, request: Request, db: AsyncSession = Depends(_get_db)):
    srepo = SessionRepository(db)
    sess = await srepo.get(req.session_id)
    if not sess:
        raise HTTPException(404, "session not found")
    # auto-title: if still default, derive from first user message
    if sess.title == "新对话":
        candidate = req.message.strip().replace("\n", " ")[:30]
        if candidate:
            sess.title = candidate
    mrepo = MessageRepository(db)
    graph = request.app.state.graph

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
