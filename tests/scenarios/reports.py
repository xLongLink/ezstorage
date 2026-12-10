from decimal import Decimal
from datetime import date
from blackhole import schemas
from tests.scenarios import canonical
from sqlalchemy.ext.asyncio import AsyncSession
from tests.reference_engines.arithmetic import calculate


async def verify_business_reports(session: AsyncSession) -> None:
    """Verify canonical reports, history, allocations, and exported provenance."""
    end = schemas.ReportFilter(end=date(2026, 12, 31))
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
    trial = await accounting.trial_balance(end)
    assert {row.account.code: row.net for row in trial.rows} == reference["balances"]
    assert trial.debit == trial.credit == reference["debits"]
    assert trial.difference == 0
    income = await accounting.income_statement(end)
    assert (income.revenue, income.expenses, income.profit) == (reference["revenue"], reference["expenses"], reference["profit"])
    sheet = await accounting.balance_sheet(end, fiscal_start=date(2026, 1, 1))
    assert (sheet.assets, sheet.liabilities, sheet.equity, sheet.difference) == (
        reference["assets"],
        reference["liabilities"],
        reference["equity"],
        0,
    )
    next_year = await accounting.balance_sheet(schemas.ReportFilter(end=date(2027, 1, 1)), fiscal_start=date(2027, 1, 1))
    assert (next_year.prior_earnings, next_year.current_profit) == (Decimal("1849.99"), Decimal("250"))
    ledger = await accounting.general_ledger(accounts["Cash"], schemas.ReportFilter(start=date(2026, 2, 1), end=end.end))
    assert ledger.opening == Decimal("10050")
    assert ledger.closing == Decimal("10249.99")
    filtered = end.model_copy(update={"dimensions": (schemas.Dimension(key="project", value="alpha"),)})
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
