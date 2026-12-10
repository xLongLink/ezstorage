from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import Column, Connection, Integer, MetaData, Table, inspect, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from blackhole import models
from tests.conftest import sqlite_engine
from tests.scenarios import canonical


def host_config(directory: Path, metadata: MetaData) -> Config:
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
    config.attributes["metadata"] = metadata
    return config


async def cycle(engine: AsyncEngine, directory: Path) -> None:
    metadata = MetaData()
    business = Table("host_records", metadata, Column("id", Integer, primary_key=True))
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
        await connection.execute(business.insert().values(id=42))
    models.register(metadata)
    config = host_config(directory, metadata)

    def generate_and_upgrade(connection: Connection) -> None:
        config.attributes["connection"] = connection
        revision = command.revision(config, message="Add accounting", autogenerate=True)
        assert revision is not None
        assert Path(revision.path).is_relative_to(directory / "migrations" / "versions")
        command.upgrade(config, "head")
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, metadata) == []

    async with engine.begin() as connection:
        await connection.run_sync(generate_and_upgrade)
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await canonical.setup(session)
        await canonical.execute(accounting, accounts, canonical.business())
        assert len((await accounting.export()).entries) == 16

    def downgrade_and_upgrade(connection: Connection) -> None:
        config.attributes["connection"] = connection
        command.downgrade(config, "base")
        assert set(inspect(connection).get_table_names()) == {"host_records", "alembic_version"}
        assert connection.scalar(select(business.c.id)) == 42
        command.upgrade(config, "head")
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, metadata) == []
        assert connection.scalar(select(business.c.id)) == 42

    async with engine.begin() as connection:
        await connection.run_sync(downgrade_and_upgrade)


async def test_host_sqlite_migration_cycle(tmp_path: Path) -> None:
    engine = sqlite_engine()
    try:
        await cycle(engine, tmp_path)
    finally:
        await engine.dispose()


@pytest.mark.postgres
async def test_host_postgres_migration_cycle(postgres_empty_engine: AsyncEngine, tmp_path: Path) -> None:
    await cycle(postgres_empty_engine, tmp_path)
