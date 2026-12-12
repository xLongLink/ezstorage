from uuid import UUID
from typing import Literal
from decimal import Decimal
from datetime import date
from ezstorages import money, schemas
from dataclasses import field, dataclass
from collections.abc import Mapping, Iterable, Sequence
from ezstorages.money import total_units

CashFlowActivity = Literal["operating", "investing", "financing", "unclassified"]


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


class CashFlowLine(schemas.Schema):
    """Classify a journal's net cash movement without allocating mixed entries."""

    entry_id: UUID
    date: date
    description: str
    activity: CashFlowActivity
    amount: Decimal


class CashFlowStatement(schemas.Schema):
    """Reconcile opening cash to closing cash by activity."""

    opening: Decimal
    operating: Decimal
    investing: Decimal
    financing: Decimal
    unclassified: Decimal
    net_change: Decimal
    closing: Decimal
    lines: tuple[CashFlowLine, ...]


class StatementLine(schemas.Schema):
    """Describe a bank deposit-positive or withdrawal-negative statement line."""

    id: schemas.Text
    date: date
    amount: schemas.Amount
    reference: str | None = None


class BankMatch(schemas.Schema):
    """Pair one statement line with exactly one book posting."""

    statement: StatementLine
    posting: BookPosting


class BankReconciliation(schemas.Schema):
    """Expose exact matches, outstanding items, and closing balance difference."""

    matches: tuple[BankMatch, ...]
    unmatched_statement: tuple[StatementLine, ...]
    unmatched_postings: tuple[BookPosting, ...]
    book_closing: Decimal
    statement_closing: Decimal
    difference: Decimal


class Budget(schemas.Schema):
    """Set an account's period budget in its natural presentation sign."""

    account_id: UUID
    amount: schemas.Amount


class BudgetActual(schemas.Schema):
    """Compare actual to budget; positive expense variance means overspending."""

    account: schemas.Account
    budget: Decimal | None
    actual: Decimal
    variance: Decimal | None


def _ledger_id(accounts: Iterable[schemas.Account]) -> UUID | None:
    ledger_id = None
    seen = set()
    for account in accounts:
        if account.id in seen:
            raise ValueError("Duplicate account")
        if ledger_id is not None and account.ledger_id != ledger_id:
            raise ValueError("Reports require one ledger")
        seen.add(account.id)
        ledger_id = account.ledger_id
    return ledger_id


def _entries(entries: tuple[schemas.Entry, ...], ledger_id: UUID | None) -> Sequence[schemas.Entry]:
    if len({entry.id for entry in entries}) != len(entries):
        raise ValueError("Duplicate entry")
    if any(entry.ledger_id != ledger_id for entry in entries):
        raise ValueError("Entries and accounts must belong to one ledger")
    return sorted(entries, key=lambda entry: (entry.date, entry.recorded_at, entry.id))


def _balances(balances: tuple[schemas.Balance, ...]) -> Sequence[schemas.Balance]:
    _ledger_id(balance.account for balance in balances)
    return sorted(balances, key=lambda balance: (balance.account.code, balance.account.id))


def _natural_units(balance: schemas.Balance) -> int:
    units = total_units(balance.net)
    return -units if balance.account.kind in {"income", "liability", "equity"} else units


def _rows(balances: Sequence[schemas.Balance], kinds: set[schemas.AccountKind]) -> tuple[AccountAmount, ...]:
    return tuple(
        AccountAmount(account=balance.account, amount=money.amount(_natural_units(balance)))
        for balance in balances
        if balance.account.kind in kinds
    )


def _total(rows: tuple[AccountAmount, ...]) -> int:
    return sum(total_units(row.amount) for row in rows)


def _posting(entry: schemas.Entry, index: int) -> BookPosting:
    posting = entry.postings[index]
    return BookPosting(
        entry_id=entry.id,
        posting_index=index,
        date=entry.date,
        key=entry.key,
        description=entry.description,
        amount=posting.amount,
        cost_center=posting.cost_center,
    )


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
    entries: tuple[schemas.Entry, ...], accounts: tuple[schemas.Account, ...], filters: schemas.ReportFilter
) -> tuple[AccountLedger, ...]:
    """Build account ledgers from complete history through the inclusive end."""
    ordered = _entries(entries, _ledger_id(accounts))
    ledgers = {account.id: _Ledger(account) for account in sorted(accounts, key=lambda account: (account.code, account.id))}
    for entry in ordered:
        if entry.date > filters.end:
            break
        for index, posting in enumerate(entry.postings):
            ledger = ledgers.get(posting.account_id)
            if ledger is None:
                raise ValueError("Posting references an unknown account")
            if filters.cost_center is not None and posting.cost_center != filters.cost_center:
                continue
            units = money.units(posting.amount)
            if filters.start is not None and entry.date < filters.start:
                ledger.opening += units
                continue
            ledger.debit += max(units, 0)
            ledger.credit += max(-units, 0)
            ledger.lines.append(LedgerLine(**_posting(entry, index).model_dump(), balance=money.amount(ledger.closing)))
    return tuple(ledger.result() for ledger in ledgers.values())


def income_statement(balances: tuple[schemas.Balance, ...]) -> IncomeStatement:
    """Summarize period movements; callers select the accounting period."""
    ordered = _balances(balances)
    income = _rows(ordered, {"income"})
    expenses = _rows(ordered, {"expense"})
    total_income = _total(income)
    total_expenses = _total(expenses)
    return IncomeStatement(
        income=income,
        expenses=expenses,
        total_income=money.amount(total_income),
        total_expenses=money.amount(total_expenses),
        net_income=money.amount(total_income - total_expenses),
        unclassified=_rows(ordered, {"unclassified"}),
    )


def balance_sheet(balances: tuple[schemas.Balance, ...]) -> BalanceSheet:
    """Summarize inception-to-date balances, retaining unclosed income in equity."""
    ordered = _balances(balances)
    assets = _rows(ordered, {"asset", "cash"})
    liabilities = _rows(ordered, {"liability"})
    equity = _rows(ordered, {"equity"})
    earnings = -sum(total_units(balance.net) for balance in ordered if balance.account.kind in {"income", "expense"})
    total_assets = _total(assets)
    total_liabilities = _total(liabilities)
    total_equity = _total(equity) + earnings
    return BalanceSheet(
        assets=assets,
        liabilities=liabilities,
        equity=equity,
        total_assets=money.amount(total_assets),
        total_liabilities=money.amount(total_liabilities),
        total_equity=money.amount(total_equity),
        earnings=money.amount(earnings),
        difference=money.amount(total_assets - total_liabilities - total_equity),
        unclassified=_rows(ordered, {"unclassified"}),
    )


def cash_flow_statement(
    entries: tuple[schemas.Entry, ...],
    accounts: tuple[schemas.Account, ...],
    filters: schemas.ReportFilter,
    *,
    activities: Mapping[UUID, CashFlowActivity] | None = None,
) -> CashFlowStatement:
    """Classify net cash by counterpart kind; leave mixed activities unclassified."""
    if filters.cost_center is not None:
        raise ValueError("Cash flow requires whole journals; cost-center filtering is not supported")
    ordered = _entries(entries, _ledger_id(accounts))
    indexed = {account.id: account for account in accounts}
    defaults: dict[str, CashFlowActivity] = {
        "income": "operating",
        "expense": "operating",
        "asset": "investing",
        "liability": "financing",
        "equity": "financing",
        "unclassified": "unclassified",
    }
    activities = activities or {}
    if any(account_id not in indexed or indexed[account_id].kind == "cash" for account_id in activities):
        raise ValueError("Activity overrides require known non-cash accounts")
    totals: dict[CashFlowActivity, int] = dict.fromkeys(defaults.values(), 0)
    if any(activity not in totals for activity in activities.values()):
        raise ValueError("Unknown cash flow activity")
    opening = 0
    lines = []
    for entry in ordered:
        if entry.date > filters.end:
            break
        cash = 0
        counterparts: set[CashFlowActivity] = set()
        for posting in entry.postings:
            account = indexed.get(posting.account_id)
            if account is None:
                raise ValueError("Posting references an unknown account")
            units = money.units(posting.amount)
            if account.kind == "cash":
                cash += units
            elif units:
                counterparts.add(activities.get(account.id, defaults[account.kind]))
        if filters.start is not None and entry.date < filters.start:
            opening += cash
            continue
        if not cash:
            continue
        activity: CashFlowActivity = next(iter(counterparts)) if len(counterparts) == 1 else "unclassified"
        totals[activity] += cash
        lines.append(
            CashFlowLine(entry_id=entry.id, date=entry.date, description=entry.description, activity=activity, amount=money.amount(cash))
        )
    net_change = sum(totals.values())
    return CashFlowStatement(
        opening=money.amount(opening),
        operating=money.amount(totals["operating"]),
        investing=money.amount(totals["investing"]),
        financing=money.amount(totals["financing"]),
        unclassified=money.amount(totals["unclassified"]),
        net_change=money.amount(net_change),
        closing=money.amount(opening + net_change),
        lines=tuple(lines),
    )


def bank_reconciliation(
    entries: tuple[schemas.Entry, ...],
    account: schemas.Account,
    statement: tuple[StatementLine, ...],
    *,
    opening_balance: Decimal | str | int = 0,
    statement_opening: Decimal | str | int = 0,
    date_tolerance: int = 0,
) -> BankReconciliation:
    """Match mutually unique equal amounts and dates, optionally requiring entry keys."""
    if account.kind != "cash":
        raise ValueError("Bank reconciliation requires a cash account")
    if isinstance(date_tolerance, bool) or not isinstance(date_tolerance, int) or date_tolerance < 0:
        raise ValueError("Date tolerance must be a nonnegative integer")
    if len({line.id for line in statement}) != len(statement):
        raise ValueError("Duplicate statement line")
    ordered = _entries(entries, account.ledger_id)
    postings = tuple(
        _posting(entry, index) for entry in ordered for index, posting in enumerate(entry.postings) if posting.account_id == account.id
    )
    by_amount: dict[Decimal, list[int]] = {}
    for index, posting in enumerate(postings):
        by_amount.setdefault(posting.amount, []).append(index)
    candidates: list[int | None] = []
    uses = [0] * len(postings)
    for line in statement:
        indices = []
        for index in by_amount.get(line.amount, ()):
            posting = postings[index]
            if abs((line.date - posting.date).days) <= date_tolerance and (line.reference is None or line.reference == posting.key):
                indices.append(index)
                uses[index] += 1
        candidates.append(indices[0] if len(indices) == 1 else None)
    unmatched_statement = []
    matched_postings = set()
    matches = []
    for line, index in zip(statement, candidates, strict=True):
        if index is None or uses[index] != 1:
            unmatched_statement.append(line)
            continue
        matches.append(BankMatch(statement=line, posting=postings[index]))
        matched_postings.add(index)
    book_closing = total_units(opening_balance) + sum(money.units(posting.amount) for posting in postings)
    statement_closing = total_units(statement_opening) + sum(total_units(line.amount) for line in statement)
    return BankReconciliation(
        matches=tuple(matches),
        unmatched_statement=tuple(unmatched_statement),
        unmatched_postings=tuple(posting for index, posting in enumerate(postings) if index not in matched_postings),
        book_closing=money.amount(book_closing),
        statement_closing=money.amount(statement_closing),
        difference=money.amount(book_closing - statement_closing),
    )


def budget_vs_actual(balances: tuple[schemas.Balance, ...], budgets: tuple[Budget, ...]) -> tuple[BudgetActual, ...]:
    """Compare period movements and budgets by account without assuming missing budgets are zero."""
    ordered = _balances(balances)
    indexed = {budget.account_id: total_units(budget.amount) for budget in budgets}
    if len(indexed) != len(budgets):
        raise ValueError("Duplicate budget account")
    if indexed.keys() - {balance.account.id for balance in ordered}:
        raise ValueError("Budget references an unknown account")
    rows = []
    for balance in ordered:
        actual = _natural_units(balance)
        budget = indexed.get(balance.account.id)
        rows.append(
            BudgetActual(
                account=balance.account,
                budget=None if budget is None else money.amount(budget),
                actual=money.amount(actual),
                variance=None if budget is None else money.amount(actual - budget),
            )
        )
    return tuple(rows)
