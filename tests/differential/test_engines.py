import pytest
from types import ModuleType
from pathlib import Path
from datetime import date
from blackhole import schemas
from tests.scenarios import canonical
from sqlalchemy.ext.asyncio import AsyncSession
from tests.reference_engines import external
from tests.reference_engines.arithmetic import calculate

pytestmark = pytest.mark.differential


@pytest.mark.parametrize("end", ["2026-01-01", "2026-01-06", "2026-03-03", "2026-03-04", "2026-12-31", "2027-01-01"])
async def test_independent_engines_agree(
    session: AsyncSession, tmp_path: Path, end: str, beancount_loader: ModuleType, hledger_binary: str
) -> None:
    """Compare historical balances and normalized statements from independently translated inputs."""
    scenario = canonical.business()
    accounting, accounts = await canonical.setup(session, scenario)
    await canonical.execute(accounting, accounts, scenario)
    filters = schemas.ReportFilter(end=date.fromisoformat(end))
    trial = await accounting.trial_balance(filters)
    actual = {row.account.code: row.net for row in trial.rows}
    calculator = calculate(scenario, end)
    bean = external.beancount(scenario, end, tmp_path / "scenario.bean", beancount_loader)
    hledger = external.hledger(scenario, end, tmp_path / "scenario.journal", hledger_binary)
    assert actual == calculator["balances"] == bean["balances"] == hledger["balances"]
    assert trial.debit == bean["debits"] == calculator["debits"]
    assert trial.credit == bean["credits"] == calculator["credits"]
    income = await accounting.income_statement(filters)
    sheet = await accounting.balance_sheet(filters, fiscal_start=date(2026, 1, 1))
    for reference in (bean, hledger):
        totals = external.statement_totals(reference["balances"], scenario)
        assert (income.revenue, income.expenses, income.profit) == (totals["revenue"], totals["expenses"], totals["profit"])
        assert (sheet.assets, sheet.liabilities, sheet.equity) == (totals["assets"], totals["liabilities"], totals["equity"])
    assert sheet.difference == trial.difference == 0
