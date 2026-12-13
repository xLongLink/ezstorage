from rich import box
from uuid import UUID
from decimal import Decimal
from rich.text import Text
from ezstorages import money, reports, schemas
from rich.table import Table
from rich.console import Console
from collections.abc import Mapping, Iterable


def _total(values: Iterable[Decimal]) -> Decimal:
    return money.amount(sum(money.total_units(value) for value in values))


def journal(
    entries: Iterable[schemas.Entry],
    *,
    account_labels: Mapping[UUID, str] | None = None,
    console: Console | None = None,
    title: str = "Journal",
) -> None:
    """Print journal postings with exact base-amount debit and credit totals."""
    entries = tuple(entries)
    labels = account_labels if account_labels is not None else {}
    cost_centers = foreign = False
    debit = credit = 0
    for entry in entries:
        for posting in entry.postings:
            cost_centers |= posting.cost_center is not None
            foreign |= posting.currency is not None
            units = money.total_units(posting.amount)
            debit += max(units, 0)
            credit += max(-units, 0)
    table = Table(title=Text(title), box=box.SIMPLE_HEAD, header_style="bold", border_style="dim", show_footer=True)
    table.add_column("Date", no_wrap=True, footer="Total")
    table.add_column("Reference")
    table.add_column("Description")
    table.add_column("Account")
    if cost_centers:
        table.add_column("Cost center")
    if foreign:
        table.add_column("Currency")
        table.add_column("Foreign amount", justify="right")
    table.add_column("Debit", justify="right", no_wrap=True, footer=f"{money.amount(debit):,.2f}")
    table.add_column("Credit", justify="right", no_wrap=True, footer=f"{money.amount(credit):,.2f}")
    for entry in entries:
        for index, posting in enumerate(entry.postings):
            label = labels.get(posting.account_id)
            row = [
                entry.date.isoformat() if index == 0 else "",
                entry.key if index == 0 else "",
                entry.description if index == 0 else "",
                label if label is not None else str(posting.account_id),
            ]
            if cost_centers:
                row.append(posting.cost_center or "")
            if foreign:
                row.extend([posting.currency or "", f"{posting.foreign_amount:,f}" if posting.foreign_amount is not None else ""])
            row.extend(
                [f"{posting.amount:,.2f}" if posting.amount > 0 else "", f"{posting.amount.copy_abs():,.2f}" if posting.amount < 0 else ""],
            )
            table.add_row(*(Text(value) for value in row), end_section=index == len(entry.postings) - 1)
    (console if console is not None else Console()).print(table)


def trial_balance(
    balances: Iterable[schemas.Balance],
    *,
    account_labels: Mapping[UUID, str] | None = None,
    console: Console | None = None,
    title: str = "Trial balance",
) -> None:
    """Print gross debit, credit, and debit-positive net balances with totals."""
    balances = tuple(balances)
    labels = account_labels if account_labels is not None else {}
    table = Table(title=Text(title), box=box.SIMPLE_HEAD, header_style="bold", border_style="dim", show_footer=True)
    table.add_column("Code", no_wrap=True, footer="Total")
    table.add_column("Account")
    for heading, values in (
        ("Debit", (balance.debit for balance in balances)),
        ("Credit", (balance.credit for balance in balances)),
        ("Net", (balance.net for balance in balances)),
    ):
        table.add_column(heading, justify="right", no_wrap=True, footer=f"{_total(values):,.2f}")
    for balance in balances:
        account = balance.account
        table.add_row(
            Text(account.code),
            Text(labels.get(account.id, account.name or account.code)),
            f"{balance.debit:,.2f}",
            f"{balance.credit:,.2f}",
            f"{balance.net:,.2f}",
        )
    (console if console is not None else Console()).print(table)


def statement(
    report: reports.IncomeStatement | reports.BalanceSheet | reports.CashFlowStatement,
    *,
    console: Console | None = None,
) -> None:
    """Display statement totals without recalculating financial results."""
    if isinstance(report, reports.IncomeStatement):
        title = "Income statement"
        rows = [("Income", report.total_income), ("Expenses", report.total_expenses), ("Net income", report.net_income)]
    elif isinstance(report, reports.BalanceSheet):
        title = "Balance sheet"
        rows = [
            ("Assets", report.total_assets),
            ("Liabilities", report.total_liabilities),
            ("Equity including earnings", report.total_equity),
            ("Difference", report.difference),
        ]
    else:
        title = "Cash flow"
        rows = [
            ("Opening cash", report.opening),
            ("Operating", report.operating),
            ("Investing", report.investing),
            ("Financing", report.financing),
            ("Unclassified", report.unclassified),
            ("Net change", report.net_change),
            ("Closing cash", report.closing),
        ]
    table = Table(box=box.SIMPLE_HEAD)
    table.add_column(title)
    table.add_column("Amount", justify="right", no_wrap=True)
    for label, value in rows:
        table.add_row(label, f"{value:,.2f}")
    if not isinstance(report, reports.CashFlowStatement):
        for item in report.unclassified:
            table.add_row(Text(f"Unclassified: {item.account.code}"), f"{item.amount:,.2f}")
    (console if console is not None else Console()).print(table)
