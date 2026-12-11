import os
import pytest
from uuid import uuid4
from blackhole import models
from sqlalchemy import text
from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Keep each test inside a caller-owned transaction."""
    async with AsyncSession(engine, expire_on_commit=False) as session, session.begin():
        yield session


@pytest.fixture(scope="session")
def postgres_url() -> str:
    """Require an explicit disposable PostgreSQL database."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.fail("Set DATABASE_URL to a disposable PostgreSQL database for PostgreSQL tests")
    return url


@pytest.fixture
async def empty_engine(postgres_url: str) -> AsyncIterator[AsyncEngine]:
    """Isolate PostgreSQL tests in independently removable schemas."""
    schema = f"test_{uuid4().hex}"
    administration = create_async_engine(postgres_url)
    try:
        async with administration.begin() as connection:
            await connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        try:
            engine = create_async_engine(postgres_url, connect_args={"server_settings": {"search_path": schema}})
            try:
                yield engine
            finally:
                await engine.dispose()
        finally:
            async with administration.begin() as connection:
                await connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    finally:
        await administration.dispose()


@pytest.fixture
async def engine(empty_engine: AsyncEngine) -> AsyncEngine:
    """Create accounting tables inside the test-owned PostgreSQL schema."""
    engine = empty_engine
    async with engine.begin() as connection:
        await connection.run_sync(models.Base.metadata.create_all)
    return engine
