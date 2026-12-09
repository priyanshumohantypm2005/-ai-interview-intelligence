from collections.abc import AsyncGenerator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings


def create_engine_for_settings(settings: Settings) -> AsyncEngine:
    """Create a configured AsyncEngine for the given settings."""
    url = settings.DATABASE_URL
    is_sqlite = url.startswith("sqlite")

    engine_kwargs: dict = {
        "echo": settings.DATABASE_ECHO,
        "future": True,
    }

    if not is_sqlite:
        engine_kwargs.update(
            {
                "pool_size": settings.DATABASE_POOL_SIZE,
                "max_overflow": settings.DATABASE_MAX_OVERFLOW,
                "pool_timeout": settings.DATABASE_POOL_TIMEOUT,
                "pool_recycle": settings.DATABASE_POOL_RECYCLE,
                "pool_pre_ping": True,
            }
        )
    else:
        engine_kwargs["connect_args"] = {"check_same_thread": False}

    return create_async_engine(url, **engine_kwargs)


@lru_cache
def get_async_engine() -> AsyncEngine:
    """Cached singleton AsyncEngine instance."""
    return create_engine_for_settings(get_settings())


def get_session_factory(engine: AsyncEngine | None = None) -> async_sessionmaker[AsyncSession]:
    """Create an async_sessionmaker bound to the given or default engine."""
    active_engine = engine or get_async_engine()
    return async_sessionmaker(
        bind=active_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


# Default session factory bound to cached async engine
async_session_factory = get_session_factory()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Async generator yielding a scoped database session with automatic transaction management."""
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
