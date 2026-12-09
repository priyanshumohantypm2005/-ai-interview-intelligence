from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI route dependency providing a scoped AsyncSession per request."""
    async for session in get_db_session():
        yield session
