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
