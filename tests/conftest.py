import os
import pytest
from uuid import uuid4
from blackhole import models
from sqlalchemy import text, event
from collections.abc import Iterator, AsyncIterator
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from testcontainers.community.postgres import PostgresContainer


def sqlite_engine(url: str = "sqlite+aiosqlite:///:memory:") -> AsyncEngine:
    """Enable foreign keys and explicit transaction control for host-managed SQLite."""
    engine = create_async_engine(url)

    @event.listens_for(engine.sync_engine, "connect")
    def connect(connection: object, _: object) -> None:
        connection.isolation_level = None  # type: ignore[attr-defined]
        cursor = connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    @event.listens_for(engine.sync_engine, "begin")
    def begin(connection: object) -> None:
        connection.exec_driver_sql("BEGIN")  # type: ignore[attr-defined]

    return engine


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    """Provide an isolated SQLite accounting schema."""
    engine = sqlite_engine()
    try:
        async with engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Keep each test inside a caller-owned transaction."""
    async with AsyncSession(engine, expire_on_commit=False) as session, session.begin():
        yield session


@pytest.fixture(scope="session")
def postgres_url() -> Iterator[str]:
    """Use an explicit disposable database or start the pinned PostgreSQL container."""
    url = os.environ.get("DATABASE_URL")
    if url:
        yield url
    else:
        with PostgresContainer("postgres:17.7-alpine", driver="asyncpg") as postgres:
            yield postgres.get_connection_url()


@pytest.fixture
async def postgres_empty_engine(postgres_url: str) -> AsyncIterator[AsyncEngine]:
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
async def postgres_engine(postgres_empty_engine: AsyncEngine) -> AsyncEngine:
    """Create accounting tables inside the test-owned PostgreSQL schema."""
    engine = postgres_empty_engine
    async with engine.begin() as connection:
        await connection.run_sync(models.Base.metadata.create_all)
    return engine
