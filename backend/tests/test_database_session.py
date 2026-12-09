import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import Settings
from app.db.session import create_engine_for_settings, get_session_factory


def test_create_engine_sqlite():
    """Verify async engine creation for SQLite test database."""
    settings = Settings(DATABASE_URL="sqlite+aiosqlite:///:memory:")
    engine = create_engine_for_settings(settings)
    assert engine is not None
    assert engine.dialect.name == "sqlite"


def test_create_engine_postgres_config():
    """Verify async engine parameter resolution for PostgreSQL settings."""
    settings = Settings(
        DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_intelligence",
        DATABASE_POOL_SIZE=15,
        DATABASE_MAX_OVERFLOW=5,
    )
    engine = create_engine_for_settings(settings)
    assert engine is not None
    assert engine.dialect.name == "postgresql"
    assert engine.pool.size() == 15


@pytest.mark.asyncio
async def test_session_lifecycle_and_transaction():
    """Verify that sessions can execute statements, commit, and rollback correctly."""
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    session_factory = get_session_factory(test_engine)

    # 1. Normal execution
    async with session_factory() as session:
        result = await session.execute(text("SELECT 1 AS val"))
        row = result.scalar()
        assert row == 1

    # 2. Rollback on exception
    try:
        async with session_factory() as session:
            await session.execute(text("CREATE TABLE test_table (id INTEGER PRIMARY KEY);"))
            await session.commit()
            await session.execute(text("INSERT INTO test_table (id) VALUES (1);"))
            raise ValueError("Forced error to test rollback")
    except ValueError:
        pass

    # Verify state after rollback
    async with session_factory() as session:
        res = await session.execute(text("SELECT count(*) FROM test_table WHERE id = 1;"))
        assert res.scalar() == 0

    await test_engine.dispose()
