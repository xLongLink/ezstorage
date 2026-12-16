import pytest
from tests import helpers
from alembic import command
from decimal import Decimal
from pathlib import Path
from datetime import UTC, datetime
from sqlmodel import SQLModel
from sqlalchemy import (
    Date,
    Uuid,
    Table,
    Column,
    String,
    Integer,
    DateTime,
    MetaData,
    BigInteger,
    Connection,
    ForeignKey,
    CheckConstraint,
    select,
)
from alembic.config import Config
from alembic.migration import MigrationContext
from ezstorages.asyncio import Ledger
from alembic.autogenerate import compare_metadata
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


def _populate_v020(connection: Connection, sale: helpers.Sale, refund: helpers.Sale) -> None:
    metadata = MetaData()
    entries = Table(
        "accounting_entries",
        metadata,
        Column("id", Uuid, primary_key=True),
        Column("description", String, nullable=False),
        Column("date", Date, nullable=False, index=True),
        Column("recorded_at", DateTime(timezone=True), nullable=False),
        Column("reversal_of", Uuid, ForeignKey("accounting_entries.id"), unique=True),
    )
    postings = Table(
        "accounting_postings",
        metadata,
        Column("entry_id", Uuid, ForeignKey("accounting_entries.id"), primary_key=True),
        Column("position", Integer, primary_key=True),
        Column("account", String, nullable=False, index=True),
        Column("units", BigInteger, nullable=False),
        CheckConstraint("position >= 0"),
        CheckConstraint("length(account) BETWEEN 1 AND 255 AND account = trim(account)"),
        CheckConstraint("units != 0 AND units = CAST(units AS BIGINT) AND units BETWEEN -9000000000000000000 AND 9000000000000000000"),
    )
    periods = Table(
        "accounting_closed_periods",
        metadata,
        Column("start", Date, primary_key=True),
        Column("end", Date, nullable=False),
        Column("recorded_at", DateTime(timezone=True), nullable=False),
        CheckConstraint('start <= "end"'),
    )
    metadata.create_all(connection)
    recorded = datetime.now(UTC)
    for request, original in ((sale, None), (refund, sale["id"])):
        connection.execute(
            entries.insert().values(
                id=request["id"],
                description=request["description"],
                date=request["date"],
                recorded_at=recorded,
                reversal_of=original,
            ),
        )
        for position, (account, amount) in enumerate(request["postings"]):
            units = int(amount * 100)
            connection.execute(postings.insert().values(entry_id=request["id"], position=position, account=account, units=units))
    connection.execute(periods.insert().values(start=sale["date"], end=sale["date"], recorded_at=recorded))


async def test_populated_v020_books(backend: AsyncEngine) -> None:
    """Open committed v0.2.0 books without schema changes or losing accounting history."""
    sale = helpers.sale()
    refund = helpers.sale(amount=Decimal("-10.01"))
    refund["description"] = "Refund"
    async with backend.begin() as connection:
        await connection.run_sync(_populate_v020, sale, refund)

    def check_schema(connection: Connection) -> None:
        assert compare_metadata(MigrationContext.configure(connection), SQLModel.metadata) == []

    async with backend.begin() as connection:
        await connection.run_sync(check_schema)
    async with AsyncSession(backend) as session, session.begin():
        ledger = Ledger(session)
        assert (await ledger.post(**sale)).id == sale["id"]
        reversal = await ledger.reverse(sale["id"], date=refund["date"], description=refund["description"], id=refund["id"])
        assert reversal.reversal_of == sale["id"]
        with pytest.raises(ValueError, match="closed period"):
            await ledger.post(**helpers.sale())
        assert {entry.id for entry in await ledger.journal()} == {sale["id"], refund["id"]}
        cash, sales = await ledger.balance()
        assert cash.debit == cash.credit == sales.debit == sales.credit == Decimal("10.01")
        assert cash.net == sales.net == 0


async def test_host_migration(backend: AsyncEngine, tmp_path: Path) -> None:
    """Upgrade, downgrade, and re-upgrade without losing existing business data."""
    metadata = MetaData()
    business = Table("entries", metadata, Column("id", Integer, primary_key=True))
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
        ledger = Ledger(session)
        entry = await ledger.post(**helpers.sale())
        assert await ledger.journal(end=entry.date) == (entry,)
