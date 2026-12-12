import os
import pytest
from uuid import uuid4
from pathlib import Path
from ezstorage import models, database
from contextlib import AsyncExitStack, asynccontextmanager
from sqlalchemy import text
from collections.abc import AsyncIterator, AsyncGenerator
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
        pytest.skip("Set DATABASE_URL to run PostgreSQL tests")
    return url


@asynccontextmanager
async def postgres_engine(postgres_url: str) -> AsyncGenerator[AsyncEngine]:
    """Isolate PostgreSQL tests in independently removable schemas."""
    schema = f"test_{uuid4().hex}"
    async with AsyncExitStack() as stack:
        administration = create_async_engine(postgres_url)
        stack.push_async_callback(administration.dispose)
        async with administration.begin() as connection:
            await connection.execute(text(f'CREATE SCHEMA "{schema}"'))

        async def drop_schema() -> None:
            async with administration.begin() as connection:
                await connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))

        stack.push_async_callback(drop_schema)
        engine = create_async_engine(postgres_url, connect_args={"server_settings": {"search_path": schema}})
        stack.push_async_callback(engine.dispose)
        yield engine


@pytest.fixture(params=["sqlite", "postgresql"])
async def backend(request: pytest.FixtureRequest, tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """Run the same accounting contracts against both supported databases."""
    async with AsyncExitStack() as stack:
        if request.param == "sqlite":
            engine = database.create_engine(f"sqlite+aiosqlite:///{tmp_path / 'accounting.db'}")
            stack.push_async_callback(engine.dispose)
        else:
            url = request.getfixturevalue("postgres_url")
            engine = await stack.enter_async_context(postgres_engine(url))
        yield engine


@pytest.fixture
async def engine(backend: AsyncEngine) -> AsyncEngine:
    """Install accounting tables for integration scenarios."""
    async with backend.begin() as connection:
        await connection.run_sync(models.Base.metadata.create_all)
    return backend
