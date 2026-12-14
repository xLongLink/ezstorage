from uuid import UUID
from decimal import Decimal
from datetime import date
from ezstorages import money, schemas
from dataclasses import field, dataclass
from collections.abc import Iterable, Sequence

_UNKNOWN_ACCOUNT = "Posting references an unknown account"


class AccountAmount(schemas.Schema):
    """Expose an account and its presentation-signed amount."""

    account: schemas.Account
    amount: Decimal


class BookPosting(schemas.Schema):
    """Identify an individual posting without losing its journal position."""

    entry_id: UUID
    posting_index: int
    date: date
    key: str
    description: str
    amount: Decimal
    cost_center: str | None


class LedgerLine(BookPosting):
    """Add the debit-positive running balance after one posting."""

    balance: Decimal


class AccountLedger(schemas.Schema):
    """Expose opening, gross movements, and closing for one account."""

    account: schemas.Account
    opening: Decimal
    lines: tuple[LedgerLine, ...]
    debit: Decimal
    credit: Decimal
    closing: Decimal


class IncomeStatement(schemas.Schema):
    """Expose credit-positive income and debit-positive expenses."""

    income: tuple[AccountAmount, ...]
    expenses: tuple[AccountAmount, ...]
    total_income: Decimal
    total_expenses: Decimal
    net_income: Decimal
    unclassified: tuple[AccountAmount, ...]


class BalanceSheet(schemas.Schema):
    """Expose the accounting equation, including unclosed earnings."""

    assets: tuple[AccountAmount, ...]
    liabilities: tuple[AccountAmount, ...]
    equity: tuple[AccountAmount, ...]
    total_assets: Decimal
    total_liabilities: Decimal
    total_equity: Decimal
    earnings: Decimal
    difference: Decimal
    unclassified: tuple[AccountAmount, ...]


def _source_id(accounts: Iterable[schemas.Account]) -> UUID | None:
    source_id = None
    seen = set()
    for account in accounts:
        if account.id in seen:
            msg = "Duplicate account"
            raise ValueError(msg)
        if source_id is None:
            source_id = account.source_id
        elif account.source_id != source_id:
            msg = "Reports require one ledger"
            raise ValueError(msg)
        seen.add(account.id)
    return source_id


def _entries(entries: tuple[schemas.Entry, ...], source_id: UUID | None, end: date) -> Sequence[schemas.Entry]:
    seen = set()
    selected = []
    for entry in entries:
        if entry.id in seen:
            msg = "Duplicate entry"
            raise ValueError(msg)
        seen.add(entry.id)
        if entry.source_id != source_id:
            msg = "Entries and accounts must belong to one ledger"
            raise ValueError(msg)
        if entry.date <= end:
            selected.append(entry)
    selected.sort(key=lambda entry: (entry.date, entry.recorded_at, entry.id))
    return selected


def _account_order(account: schemas.Account) -> tuple[str, UUID]:
    return account.code, account.id


def _balances(balances: tuple[schemas.Balance, ...]) -> Sequence[schemas.Balance]:
    _source_id(balance.account for balance in balances)
    return sorted(balances, key=lambda balance: _account_order(balance.account))


def _natural_units(balance: schemas.Balance) -> int:
    units = money.total_units(balance.net)
    return -units if balance.account.kind in {"income", "liability", "equity"} else units


def _unclassified_row(balance: schemas.Balance) -> AccountAmount:
    return AccountAmount(account=balance.account, amount=money.amount(_natural_units(balance)))


@dataclass
class _Section:
    rows: list[AccountAmount] = field(default_factory=list)
    total: int = 0

    def add(self, balance: schemas.Balance) -> None:
        units = _natural_units(balance)
        self.total += units
        self.rows.append(AccountAmount(account=balance.account, amount=money.amount(units)))


@dataclass
class _Ledger:
    account: schemas.Account
    opening: int = 0
    debit: int = 0
    credit: int = 0
    lines: list[LedgerLine] = field(default_factory=list)

    @property
    def closing(self) -> int:
        return self.opening + self.debit - self.credit

    def result(self) -> AccountLedger:
        return AccountLedger(
            account=self.account,
            opening=money.amount(self.opening),
            lines=tuple(self.lines),
            debit=money.amount(self.debit),
            credit=money.amount(self.credit),
            closing=money.amount(self.closing),
        )


def general_ledger(
    entries: tuple[schemas.Entry, ...],
    accounts: tuple[schemas.Account, ...],
    filters: schemas.ReportFilter,
) -> tuple[AccountLedger, ...]:
    """Build account ledgers from complete history through the inclusive end.

    Returns:
        Opening balances, running lines and closing balances in account code order.

    Raises:
        ValueError: History contains unknown accounts, duplicates or mixed ledgers.

    """
    ordered = _entries(entries, _source_id(accounts), filters.end)
    ledgers = {account.id: _Ledger(account) for account in sorted(accounts, key=_account_order)}
    for entry in ordered:
        before_period = filters.start is not None and entry.date < filters.start
        for index, posting in enumerate(entry.postings):
            ledger = ledgers.get(posting.account_id)
            if ledger is None:
                raise ValueError(_UNKNOWN_ACCOUNT)
            if filters.cost_center is not None and posting.cost_center != filters.cost_center:
                continue
            units = money.units(posting.amount)
            if before_period:
                ledger.opening += units
                continue
            debit, credit = money.debit_credit(units)
            ledger.debit += debit
            ledger.credit += credit
            line = LedgerLine(
                entry_id=entry.id,
                posting_index=index,
                date=entry.date,
                key=entry.key,
                description=entry.description,
                amount=posting.amount,
                cost_center=posting.cost_center,
                balance=money.amount(ledger.closing),
            )
            ledger.lines.append(line)
    return tuple(ledger.result() for ledger in ledgers.values())


def income_statement(balances: tuple[schemas.Balance, ...]) -> IncomeStatement:
    """Summarize movements for the caller's accounting period.

    Returns:
        Credit-positive income, debit-positive expenses and their difference.

    """
    income, expenses = _Section(), _Section()
    unclassified = []
    for balance in _balances(balances):
        match balance.account.kind:
            case "income":
                income.add(balance)
            case "expense":
                expenses.add(balance)
            case "unclassified":
                unclassified.append(_unclassified_row(balance))
    return IncomeStatement(
        income=tuple(income.rows),
        expenses=tuple(expenses.rows),
        total_income=money.amount(income.total),
        total_expenses=money.amount(expenses.total),
        net_income=money.amount(income.total - expenses.total),
        unclassified=tuple(unclassified),
    )


def balance_sheet(balances: tuple[schemas.Balance, ...]) -> BalanceSheet:
    """Summarize inception-to-date balances.

    Returns:
        Assets, liabilities and equity including unclosed earnings, plus any imbalance.

    """
    assets, liabilities, equity = _Section(), _Section(), _Section()
    sections = {"asset": assets, "cash": assets, "liability": liabilities, "equity": equity}
    unclassified = []
    earnings = 0
    for balance in _balances(balances):
        kind = balance.account.kind
        if kind in {"income", "expense"}:
            earnings -= money.total_units(balance.net)
        elif kind == "unclassified":
            unclassified.append(_unclassified_row(balance))
        else:
            sections[kind].add(balance)
    total_equity = equity.total + earnings
    return BalanceSheet(
        assets=tuple(assets.rows),
        liabilities=tuple(liabilities.rows),
        equity=tuple(equity.rows),
        total_assets=money.amount(assets.total),
        total_liabilities=money.amount(liabilities.total),
        total_equity=money.amount(total_equity),
        earnings=money.amount(earnings),
        difference=money.amount(assets.total - liabilities.total - total_equity),
        unclassified=tuple(unclassified),
    )
