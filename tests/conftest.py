import os
from collections.abc import AsyncIterator, Iterator
from uuid import uuid4

import pytest
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from testcontainers.community.postgres import PostgresContainer

from blackhole import models


def sqlite_engine(url: str = "sqlite+aiosqlite:///:memory:") -> AsyncEngine:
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
    engine = sqlite_engine()
    async with engine.begin() as connection:
        await connection.run_sync(models.Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    async with AsyncSession(engine, expire_on_commit=False) as session, session.begin():
        yield session


@pytest.fixture(scope="session")
def postgres_url() -> Iterator[str]:
    url = os.environ.get("DATABASE_URL")
    if url:
        yield url
    else:
        with PostgresContainer("postgres:17.7-alpine", driver="asyncpg") as postgres:
            yield postgres.get_connection_url()


@pytest.fixture
async def postgres_empty_engine(postgres_url: str) -> AsyncIterator[AsyncEngine]:
    schema = f"test_{uuid4().hex}"
    administration = create_async_engine(postgres_url)
    async with administration.begin() as connection:
        await connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_async_engine(postgres_url, connect_args={"server_settings": {"search_path": schema}})
    yield engine
    await engine.dispose()
    async with administration.begin() as connection:
        await connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    await administration.dispose()


@pytest.fixture
async def postgres_engine(postgres_empty_engine: AsyncEngine) -> AsyncEngine:
    engine = postgres_empty_engine
    async with engine.begin() as connection:
        await connection.run_sync(models.Base.metadata.create_all)
    return engine
