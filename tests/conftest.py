import os
import docker
import pytest
import secrets
from uuid import uuid4
from pathlib import Path
from contextlib import AsyncExitStack, closing, asynccontextmanager
from ezstorages import models, database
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
    async with AsyncExitStack() as stack:
        engine = create_async_engine(postgres_url, connect_args={"server_settings": {"search_path": schema}})
        stack.push_async_callback(engine.dispose)
        async with engine.begin() as connection:
            await connection.execute(CreateSchema(schema))

        @stack.push_async_callback
        async def drop_schema() -> None:
            async with engine.begin() as connection:
                await connection.execute(DropSchema(schema, cascade=True))

        yield engine


@pytest.fixture(params=["sqlite", "postgresql"])
async def backend(request: pytest.FixtureRequest, tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """Run the same accounting contracts against both supported databases.

    Yields:
        A fresh SQLite or PostgreSQL engine without accounting tables.

    """
    async with AsyncExitStack() as stack:
        if request.param == "sqlite":
            engine = database.create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'accounting.db'}")
            stack.push_async_callback(engine.dispose)
        else:
            url = request.getfixturevalue("postgres_url")
            engine = await stack.enter_async_context(postgres_engine(url))
        yield engine


@pytest.fixture
async def engine(backend: AsyncEngine) -> AsyncEngine:
    """Install accounting tables for integration scenarios.

    Returns:
        The initialized test engine.

    """
    async with backend.begin() as connection:
        await connection.run_sync(models.Base.metadata.create_all)
    return backend
