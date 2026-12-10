import pytest
from uuid import uuid4
from decimal import Decimal, localcontext
from datetime import date
from blackhole import Accounting, models, schemas, exceptions
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from tests.scenarios import canonical
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from tests.reference_engines.arithmetic import calculate

END = schemas.ReportFilter(end=date(2026, 12, 31))


async def test_business_statements_history_dimensions_and_export(session: AsyncSession) -> None:
    """Reproduce canonical balances, statements, allocations, and exported provenance."""
    scenario = canonical.business()
    accounting, accounts = await canonical.setup(session, scenario)
    await canonical.execute(accounting, accounts, scenario)
    expected = scenario["expected"]
    reference = calculate(scenario, scenario["report_end"])
    for key, value in expected.items():
        if key == "balances":
            assert reference[key] == {name: Decimal(amount) for name, amount in value.items()}
        else:
            assert reference[key] == Decimal(value)
    trial = await accounting.trial_balance(END)
    assert {row.account.code: row.net for row in trial.rows} == reference["balances"]
    assert trial.debit == trial.credit == reference["debits"]
    assert trial.difference == 0
    income = await accounting.income_statement(END)
    assert (income.revenue, income.expenses, income.profit) == (reference["revenue"], reference["expenses"], reference["profit"])
    sheet = await accounting.balance_sheet(END, fiscal_start=date(2026, 1, 1))
    assert (sheet.assets, sheet.liabilities, sheet.equity, sheet.difference) == (
        reference["assets"],
        reference["liabilities"],
        reference["equity"],
        0,
    )
    next_year = await accounting.balance_sheet(schemas.ReportFilter(end=date(2027, 1, 1)), fiscal_start=date(2027, 1, 1))
    assert (next_year.prior_earnings, next_year.current_profit) == (Decimal("1849.99"), Decimal("250"))
    ledger = await accounting.general_ledger(accounts["Cash"], schemas.ReportFilter(start=date(2026, 2, 1), end=END.end))
    assert ledger.opening == Decimal("10050")
    assert ledger.closing == Decimal("10249.99")
    filtered = END.model_copy(update={"dimensions": (schemas.Dimension(key="project", value="alpha"),)})
    project = await accounting.income_statement(filtered)
    assert (project.revenue, project.expenses, project.profit) == (400, 60, 340)
    project_sheet = await accounting.balance_sheet(filtered, fiscal_start=date(2026, 4, 2))
    assert (project_sheet.assets, project_sheet.prior_earnings, project_sheet.current_profit, project_sheet.difference) == (
        340,
        400,
        -60,
        0,
    )
    sales_sheet = await accounting.balance_sheet(
        filtered.model_copy(update={"account_id": accounts["Sales"]}), fiscal_start=date(2026, 4, 2)
    )
    assert (sales_sheet.prior_earnings, sales_sheet.current_profit, sales_sheet.equity) == (400, 0, 400)
    exported = await accounting.export()
    assert schemas.Export.model_validate_json(exported.model_dump_json()) == exported
    assert (await accounting.export()).model_dump_json() == exported.model_dump_json()
    reversal = next(entry for entry in exported.entries if entry.key == "reversal")
    corrected = next(entry for entry in exported.entries if entry.key == "correction")
    assert reversal.reverses_id == corrected.id


async def test_rejections_leave_state_intact_and_session_usable(session: AsyncSession) -> None:
    """Reject invalid writes without losing earlier entries or the host transaction."""
    accounting, accounts = await canonical.setup(session)
    valid = schemas.Journal(
        date=date(2026, 1, 1),
        key="sale",
        description="Sale",
        postings=(
            schemas.Posting(
                account_id=accounts["Cash"],
                amount="12.3400",
                dimensions=(schemas.Dimension(key="project", value="override"),),
                reference="receipt:1",
            ),
            schemas.Posting(account_id=accounts["Sales"], amount="-12.340"),
        ),
        reference="external:sale:1",
        dimensions=(schemas.Dimension(key="project", value="default"),),
    )
    original = await accounting.post(valid)
    assert original == (await accounting.export()).entries[0]
    assert original.postings[0].dimensions == (schemas.Dimension(key="project", value="override"),)
    assert original.postings[1].dimensions == valid.dimensions
    assert (await accounting.post(valid)).id == original.id
    normalized = valid.model_copy(
        update={
            "postings": tuple(posting.model_copy(update={"amount": posting.amount.quantize(Decimal("0.01"))}) for posting in valid.postings)
        }
    )
    assert (await accounting.post(normalized)).id == original.id
    with pytest.raises(exceptions.IdempotencyError):
        await accounting.post(valid.model_copy(update={"description": "Changed"}))
    bad_postings = (
        (schemas.Posting(account_id=accounts["Cash"], amount="12.34"), schemas.Posting(account_id=accounts["Sales"], amount="-12.33")),
        (schemas.Posting(account_id=accounts["Cash"], amount="0"), schemas.Posting(account_id=accounts["Sales"], amount="0")),
        (schemas.Posting(account_id=uuid4(), amount="12.34"), schemas.Posting(account_id=accounts["Sales"], amount="-12.34")),
    )
    for postings in bad_postings:
        with pytest.raises(exceptions.AccountingError):
            await accounting.post(valid.model_copy(update={"key": str(uuid4()), "postings": postings}))
    with pytest.raises(exceptions.AccountingError, match="fractional minor units"):
        await accounting.post(
            valid.model_copy(
                update={
                    "key": "precision",
                    "postings": (
                        schemas.Posting(account_id=accounts["Cash"], amount="1.001"),
                        schemas.Posting(account_id=accounts["Sales"], amount="-1.001"),
                    ),
                }
            )
        )
    await accounting.set_account_active(accounts["Cash"], active=False)
    with pytest.raises(exceptions.AccountingError):
        await accounting.post(valid.model_copy(update={"key": "inactive"}))
    await accounting.set_account_active(accounts["Cash"], active=True)
    with pytest.raises(exceptions.AccountingError):
        await accounting.post(valid.model_copy(update={"key": "outside", "date": date(2025, 12, 31)}))
    period = (await accounting.export()).periods[0]
    closed = await accounting.close_period(period.id)
    assert (await accounting.close_period(period.id)).closed_at == closed.closed_at
    assert (await accounting.export()).periods[0].closed_at == closed.closed_at
    with pytest.raises(exceptions.AccountingError, match="period is closed"):
        await accounting.post(valid.model_copy(update={"key": "locked"}))
    assert (await accounting.post(valid)).id == original.id
    assert len((await accounting.export()).entries) == 1
    assert (await accounting.balance(accounts["Cash"], END)).net == Decimal("12.34")


async def test_isolation_grants_and_account_hierarchy(session: AsyncSession) -> None:
    """Keep ledger references isolated and enforce hierarchical posting eligibility."""
    accounting, accounts = await canonical.setup(session)
    other, other_accounts = await canonical.setup(session)
    before = (await accounting.export()).accounts
    for duplicate in (
        schemas.AccountConfig(code="Cash", name="Duplicate code", kind=schemas.AccountType.ASSET),
        schemas.AccountConfig(id=accounts["Cash"], code="DuplicateID", name="Duplicate ID", kind=schemas.AccountType.ASSET),
    ):
        with pytest.raises(IntegrityError):
            await accounting.create_account(duplicate)
    assert (await accounting.export()).accounts == before
    journal = schemas.Journal(
        date=date(2026, 1, 1),
        key="isolation",
        description="Cross ledger",
        postings=(
            schemas.Posting(account_id=accounts["Cash"], amount=10),
            schemas.Posting(account_id=other_accounts["Capital"], amount=-10),
        ),
    )
    with pytest.raises(exceptions.AccountingError):
        await accounting.post(journal)
    denied = Accounting(session, accounting.ledger_id, actor="outsider", grants=frozenset({other.ledger_id}))
    with pytest.raises(exceptions.AccessError):
        await denied.trial_balance(END)
    parent = await accounting.create_account(
        schemas.AccountConfig(code="Assets", name="Assets", kind=schemas.AccountType.ASSET, postable=False)
    )
    child = await accounting.create_account(
        schemas.AccountConfig(code="PettyCash", name="Petty cash", kind=schemas.AccountType.ASSET, parent_id=parent.id)
    )
    with pytest.raises(exceptions.AccountingError):
        await accounting.create_account(
            schemas.AccountConfig(code="Bad", name="Bad", kind=schemas.AccountType.REVENUE, parent_id=parent.id)
        )
    valid = journal.model_copy(
        update={
            "postings": (
                schemas.Posting(account_id=child.id, amount=4),
                schemas.Posting(account_id=child.id, amount=6),
                schemas.Posting(account_id=accounts["Capital"], amount=-10),
            )
        }
    )
    await accounting.post(valid)
    assert (await accounting.balance(parent.id, END)).net == 10
    assert (await accounting.balance(parent.id, END.model_copy(update={"descendants": False}))).net == 0
    assert (await accounting.balance(child.id, END)).net == 10
    with pytest.raises(exceptions.AccountingError, match="Account not found"):
        await accounting.balance(other_accounts["Cash"], END)
    with pytest.raises(exceptions.AccountingError, match="Report account not found"):
        await accounting.trial_balance(END.model_copy(update={"account_id": other_accounts["Cash"]}))
    assert (await accounting.trial_balance(END)).debit == 10
    await accounting.set_account_active(parent.id, active=False)
    with pytest.raises(exceptions.AccountingError):
        await accounting.post(valid.model_copy(update={"key": "ancestor-inactive"}))
    assert len((await accounting.export()).entries) == 1
    await accounting.set_account_active(parent.id, active=True)
    await accounting.post(valid.model_copy(update={"key": "ancestor-reactivated"}))
    assert (await accounting.balance(parent.id, END)).net == 20
    assert not (await other.export()).entries


async def test_reversal_retry_and_later_period_correction(session: AsyncSession) -> None:
    """Reverse a closed-period entry once in a later period without rewriting history."""
    accounting, accounts = await canonical.setup(session)
    original = await accounting.post(
        schemas.Journal(
            date=date(2026, 1, 1),
            key="original",
            description="Original",
            dimensions=(schemas.Dimension(key="project", value="one"),),
            postings=(schemas.Posting(account_id=accounts["Cash"], amount=100), schemas.Posting(account_id=accounts["Sales"], amount=-100)),
        )
    )
    await accounting.close_period((await accounting.export()).periods[0].id)
    reversal = await accounting.reverse(original.id, date=date(2027, 1, 1), key="reverse", description="Correction")
    assert (await accounting.reverse(original.id, date=date(2027, 1, 1), key="reverse", description="Correction")).id == reversal.id
    with pytest.raises(exceptions.AccountingError):
        await accounting.reverse(original.id, date=date(2027, 1, 1), key="second", description="Duplicate")
    assert reversal.postings[0].dimensions == original.postings[0].dimensions
    assert (await accounting.balance(accounts["Cash"], schemas.ReportFilter(end=date(2027, 1, 1)))).net == 0
    assert (await accounting.balance(accounts["Cash"], END)).net == 100


async def test_large_aggregate_reports_and_reversals_ignore_decimal_context(session: AsyncSession) -> None:
    """Keep totals exact beyond posting bounds under low ambient Decimal precision."""
    accounting, accounts = await canonical.setup(session)
    request = schemas.Journal(
        date=date(2026, 1, 1),
        key="large:first",
        description="Large capital contribution",
        postings=(
            schemas.Posting(account_id=accounts["Cash"], amount="90000000000000000.00"),
            schemas.Posting(account_id=accounts["Sales"], amount="-90000000000000000.00"),
        ),
    )
    with localcontext() as context:
        context.prec = 2
        first = await accounting.post(request)
        second = await accounting.post(request.model_copy(update={"key": "large:second"}))
        trial = await accounting.trial_balance(END)
        assert trial.debit == trial.credit == Decimal("180000000000000000.00")
        assert (await accounting.balance(accounts["Cash"], END)).net == Decimal("180000000000000000.00")
        income = await accounting.income_statement(END)
        sheet = await accounting.balance_sheet(END, fiscal_start=date(2026, 1, 1))
        assert income.profit == sheet.assets == sheet.equity == Decimal("180000000000000000.00")
        assert sheet.difference == 0
        for entry in (first, second):
            await accounting.reverse(entry.id, date=entry.date, key=f"reverse:{entry.key}", description="Reverse")
        assert (await accounting.balance(accounts["Cash"], END)).net == 0


async def test_sqlite_legacy_driver_does_not_commit_released_savepoints() -> None:
    """Roll back library writes even when legacy SQLite has not started a physical transaction."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async def fail_host_transaction() -> None:
        async with AsyncSession(engine) as session, session.begin():
            await canonical.setup(session)
            raise RuntimeError("host failure")

    try:
        async with engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)
        with pytest.raises(RuntimeError, match="host failure"):
            await fail_host_transaction()
        async with AsyncSession(engine) as session:
            assert await session.scalar(select(func.count()).select_from(models.Ledger)) == 0
    finally:
        await engine.dispose()
