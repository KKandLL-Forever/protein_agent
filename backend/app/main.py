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
    app.include_router(chat_router, prefix="/api")
    try:
        from app.api.sessions import router as sessions_router
        app.include_router(sessions_router, prefix="/api")
    except ImportError:
        pass
    try:
        from app.api.health import router as health_router
        app.include_router(health_router, prefix="/api")
    except ImportError:
        @app.get("/api/health")
        async def health() -> dict[str, str]:
            return {"status": "ok"}
    return app


# Note: do not instantiate at module level until Task 17 lands sessions router.
