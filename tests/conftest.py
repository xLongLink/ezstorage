import os
import docker
import pytest
import secrets
from uuid import uuid4
from tests import helpers
from sqlmodel import SQLModel
from contextlib import closing, asynccontextmanager
from docker.errors import DockerException
from collections.abc import Iterator, AsyncIterator, AsyncGenerator
from docker.constants import DEFAULT_DOCKER_API_VERSION
from sqlalchemy.schema import DropSchema, CreateSchema
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from testcontainers.community.postgres import PostgresContainer


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Keep each test inside a caller-owned transaction.

    Yields:
        A session whose objects remain readable after commit.

    """
    async with AsyncSession(engine, expire_on_commit=False) as session, session.begin():
        yield session


@pytest.fixture(scope="session")
def postgres_url() -> Iterator[str]:
    """Share one disposable PostgreSQL server across the test session.

    Yields:
        The container's asyncpg connection URL.

    Raises:
        DockerException: The Docker client fails in CI.
        OSError: CI cannot reach the Docker daemon.

    """
    try:
        with closing(docker.from_env(version=DEFAULT_DOCKER_API_VERSION)) as client:
            client.ping()
    except (DockerException, OSError) as exc:
        if os.getenv("CI"):
            raise
        pytest.skip(f"Docker daemon is not available: {exc}")

    with PostgresContainer("postgres:17.7-alpine", password=secrets.token_urlsafe(24), driver="asyncpg") as postgres:
        yield postgres.get_connection_url()


@asynccontextmanager
async def postgres_engine(postgres_url: str) -> AsyncGenerator[AsyncEngine]:
    """Isolate PostgreSQL tests in independently removable schemas.

    Yields:
        An engine whose search path targets the temporary schema.

    """
    schema = f"test_{uuid4().hex}"
    engine = create_async_engine(postgres_url, connect_args={"server_settings": {"search_path": schema}})
    try:
        async with engine.begin() as connection:
            await connection.execute(CreateSchema(schema))
        try:
            yield engine
        finally:
            async with engine.begin() as connection:
                await connection.execute(DropSchema(schema, cascade=True))
    finally:
        await engine.dispose()


@pytest.fixture(params=["sqlite", "postgresql"])
async def backend(request: pytest.FixtureRequest) -> AsyncIterator[AsyncEngine]:
    """Run the same accounting contracts against both supported databases.

    Yields:
        A fresh SQLite or PostgreSQL engine without accounting tables.

    """
    if request.param == "postgresql":
        async with postgres_engine(request.getfixturevalue("postgres_url")) as engine:
            yield engine
        return
    tmp_path = request.getfixturevalue("tmp_path")
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'accounting.db'}", connect_args={"timeout": 30})
    helpers.configure_sqlite(engine.sync_engine)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture
async def engine(backend: AsyncEngine) -> AsyncEngine:
    """Install accounting tables for integration scenarios.

    Returns:
        The initialized test engine.

    """
    async with backend.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    return backend
