from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.config.settings import get_settings
from app.agent.graph import build_graph


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    # checkpointer uses a SEPARATE sqlite file from the business DB to avoid lock contention
    cp_path = settings.checkpoint_path if settings.sqlite_path != ":memory:" else ":memory:"
    async with AsyncSqliteSaver.from_conn_string(cp_path) as cp:
        app.state.graph = build_graph(checkpointer=cp)
        yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Protein Agent", lifespan=lifespan)
    # Default graph (used when lifespan hasn't run, e.g. httpx ASGITransport in tests).
    # Lifespan will override with an AsyncSqliteSaver-backed graph for production.
    app.state.graph = build_graph(checkpointer=MemorySaver())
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
