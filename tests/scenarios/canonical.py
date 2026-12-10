import json
from datetime import date
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from blackhole import Accounting, schemas


def business() -> dict[str, Any]:
    return json.loads(Path(__file__).with_name("business.json").read_text())


async def setup(session: AsyncSession, scenario: dict[str, Any] | None = None) -> tuple[Accounting, dict[str, UUID]]:
    scenario = scenario or business()
    ledger_id = uuid4()
    accounting = Accounting(session, ledger_id, actor="test:accountant", grants=frozenset({ledger_id}))
    await accounting.create_ledger(
        schemas.LedgerConfig(
            id=ledger_id,
            name=scenario["name"],
            scope="organization:test",
            currency=scenario["currency"],
            scale=scenario["scale"],
        )
    )
    for period in scenario["periods"]:
        await accounting.create_period(schemas.PeriodConfig.model_validate(period))
    accounts = {}
    for name, kind in scenario["accounts"].items():
        account = await accounting.create_account(schemas.AccountConfig(code=name, name=name, kind=kind))
        accounts[name] = account.id
    return accounting, accounts


def journal(transaction: dict[str, Any], accounts: dict[str, UUID], entries: dict[str, UUID]) -> schemas.Journal:
    return schemas.Journal(
        date=date.fromisoformat(transaction["date"]),
        key=transaction["key"],
        description=transaction["description"],
        corrects_id=entries.get(transaction.get("corrects", "")),
        dimensions=tuple(schemas.Dimension(key=k, value=v) for k, v in transaction.get("dimensions", {}).items()),
        postings=tuple(
            schemas.Posting(
                account_id=accounts[line[0]],
                amount=line[1],
                dimensions=tuple(
                    schemas.Dimension(key=k, value=v) for k, v in (line[2] if len(line) > 2 else {}).items()
                ),
            )
            for line in transaction["lines"]
        ),
    )


async def execute(accounting: Accounting, accounts: dict[str, UUID], scenario: dict[str, Any]) -> None:
    entries = {}
    for transaction in scenario["transactions"]:
        if "reverses" in transaction:
            entry = await accounting.reverse(
                entries[transaction["reverses"]],
                date=date.fromisoformat(transaction["date"]),
                key=transaction["key"],
                description=transaction["description"],
            )
        else:
            entry = await accounting.post(journal(transaction, accounts, entries))
        entries[transaction["key"]] = entry.id
