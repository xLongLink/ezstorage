from tests import helpers
from alembic import command
from pathlib import Path
from sqlmodel import SQLModel
from sqlalchemy import Table, Column, Integer, MetaData, Connection, select
from alembic.config import Config
from alembic.migration import MigrationContext
from ezstorages.asyncio import Accounting
from alembic.autogenerate import compare_metadata
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


async def test_host_migration(backend: AsyncEngine, tmp_path: Path) -> None:
    """Upgrade, downgrade, and re-upgrade without losing existing business data."""
    metadata = MetaData()
    business = Table("host_records", metadata, Column("id", Integer, primary_key=True))
    record_id = 42
    async with backend.begin() as connection:
        await connection.run_sync(metadata.create_all)
        await connection.execute(business.insert().values(id=record_id))
    target_metadata = [metadata, SQLModel.metadata]
    config = Config(str(tmp_path / "alembic.ini"))
    command.init(config, str(tmp_path / "migrations"))
    template = tmp_path / "migrations" / "script.py.mako"
    template.write_text(template.read_text().replace("import sqlalchemy as sa", "import sqlalchemy as sa\nimport sqlmodel"))
    (tmp_path / "migrations" / "env.py").write_text(
        "from alembic import context\n"
        "\n"
        "config = context.config\n"
        "context.configure(\n"
        "    connection=config.attributes['connection'],\n"
        "    target_metadata=config.attributes['metadata'],\n"
        ")\n"
        "with context.begin_transaction():\n"
        "    context.run_migrations()\n",
    )
    config.attributes["metadata"] = target_metadata

    def generate_and_round_trip(connection: Connection) -> None:
        config.attributes["connection"] = connection
        command.revision(config, message="Add accounting", autogenerate=True)
        command.upgrade(config, "head")
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, target_metadata) == []
        assert connection.scalar(select(business.c.id)) == record_id
        command.downgrade(config, "base")
        assert compare_metadata(context, metadata) == []
        assert connection.scalar(select(business.c.id)) == record_id
        command.upgrade(config, "head")
        assert compare_metadata(context, target_metadata) == []
        assert connection.scalar(select(business.c.id)) == record_id

    async with backend.begin() as connection:
        await connection.run_sync(generate_and_round_trip)
    async with AsyncSession(backend) as session, session.begin():
        accounting = Accounting(session, actor="test:accountant")
        entry = await accounting.post(helpers.sale())
        assert await accounting.journal(end=entry.date) == (entry,)
