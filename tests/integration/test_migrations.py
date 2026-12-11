import pytest
from tests import helpers
from alembic import command
from pathlib import Path
from blackhole import models, schemas
from sqlalchemy import Table, Column, Integer, MetaData, Connection, select
from alembic.config import Config
from tests.conftest import sqlite_engine
from alembic.migration import MigrationContext
from alembic.autogenerate import compare_metadata
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


async def migrate(engine: AsyncEngine, directory: Path) -> None:
    """Generate an initial host revision and preserve existing business data."""
    metadata = MetaData()
    business = Table("host_records", metadata, Column("id", Integer, primary_key=True))
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
        await connection.execute(business.insert().values(id=42))
    target_metadata = [metadata, models.Base.metadata]
    config = Config(str(directory / "alembic.ini"))
    command.init(config, str(directory / "migrations"))
    (directory / "migrations" / "env.py").write_text(
        "from alembic import context\n"
        "\n"
        "config = context.config\n"
        "context.configure(\n"
        "    connection=config.attributes['connection'],\n"
        "    target_metadata=config.attributes['metadata'],\n"
        ")\n"
        "with context.begin_transaction():\n"
        "    context.run_migrations()\n"
    )
    config.attributes["metadata"] = target_metadata

    def generate_and_upgrade(connection: Connection) -> None:
        config.attributes["connection"] = connection
        command.revision(config, message="Add accounting", autogenerate=True)
        command.upgrade(config, "head")
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, target_metadata) == []
        assert connection.scalar(select(business.c.id)) == 42

    async with engine.begin() as connection:
        await connection.run_sync(generate_and_upgrade)
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await helpers.setup(session)
        entry = await accounting.post(helpers.sale(accounts))
        assert (await accounting.journal(schemas.ReportFilter(end=entry.date))) == (entry,)


async def test_host_sqlite_migration(tmp_path: Path) -> None:
    """Generate and execute accounting revisions in a SQLite host project."""
    engine = sqlite_engine()
    try:
        await migrate(engine, tmp_path)
    finally:
        await engine.dispose()


@pytest.mark.postgres
async def test_host_postgres_migration(postgres_empty_engine: AsyncEngine, tmp_path: Path) -> None:
    """Generate and execute accounting revisions in a PostgreSQL host project."""
    await migrate(postgres_empty_engine, tmp_path)
