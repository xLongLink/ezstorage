from uuid import UUID
from typing import Unpack, Literal, TypedDict
from decimal import Decimal
from datetime import date
from ezstorages import money, schemas
from collections import defaultdict
from dataclasses import field, dataclass
from collections.abc import Mapping, Iterable, Sequence

CashFlowActivity = Literal["operating", "investing", "financing", "unclassified"]

_DEFAULT_ACTIVITIES: Mapping[schemas.AccountKind, CashFlowActivity] = {
    "income": "operating",
    "expense": "operating",
    "asset": "investing",
    "liability": "financing",
    "equity": "financing",
    "unclassified": "unclassified",
}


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


def _source_id(accounts: Iterable[schemas.Account]) -> UUID | None:
    source_id = None
    seen = set()
    for account in accounts:
        if account.id in seen:
            msg = "Duplicate account"
            raise ValueError(msg)
        if source_id is not None and account.source_id != source_id:
            msg = "Reports require one ledger"
            raise ValueError(msg)
        seen.add(account.id)
        source_id = account.source_id
    return source_id


def _entries(entries: tuple[schemas.Entry, ...], source_id: UUID | None, end: date = date.max) -> Sequence[schemas.Entry]:
    if len({entry.id for entry in entries}) != len(entries):
        msg = "Duplicate entry"
        raise ValueError(msg)
    if any(entry.source_id != source_id for entry in entries):
        msg = "Entries and accounts must belong to one ledger"
        raise ValueError(msg)
    return sorted((entry for entry in entries if entry.date <= end), key=lambda entry: (entry.date, entry.recorded_at, entry.id))


def _balances(balances: tuple[schemas.Balance, ...]) -> Sequence[schemas.Balance]:
    _source_id(balance.account for balance in balances)
    return sorted(balances, key=lambda balance: (balance.account.code, balance.account.id))


def _natural_units(balance: schemas.Balance) -> int:
    units = money.total_units(balance.net)
    return -units if balance.account.kind in {"income", "liability", "equity"} else units


def _rows(balances: Sequence[schemas.Balance], kinds: set[schemas.AccountKind]) -> tuple[tuple[AccountAmount, ...], int]:
    rows = []
    total = 0
    for balance in balances:
        if balance.account.kind in kinds:
            units = _natural_units(balance)
            total += units
            rows.append(AccountAmount(account=balance.account, amount=money.amount(units)))
    return tuple(rows), total


def _posting_fields(entry: schemas.Entry, index: int) -> dict[str, object]:
    posting = entry.postings[index]
    return {
        "entry_id": entry.id,
        "posting_index": index,
        "date": entry.date,
        "key": entry.key,
        "description": entry.description,
        "amount": posting.amount,
        "cost_center": posting.cost_center,
    }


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
    ledgers = {account.id: _Ledger(account) for account in sorted(accounts, key=lambda account: (account.code, account.id))}
    for entry in ordered:
        for index, posting in enumerate(entry.postings):
            ledger = ledgers.get(posting.account_id)
            if ledger is None:
                msg = "Posting references an unknown account"
                raise ValueError(msg)
            if filters.cost_center is not None and posting.cost_center != filters.cost_center:
                continue
            units = money.units(posting.amount)
            if filters.start is not None and entry.date < filters.start:
                ledger.opening += units
                continue
            ledger.debit += max(units, 0)
            ledger.credit += max(-units, 0)
            fields = _posting_fields(entry, index)
            fields["balance"] = money.amount(ledger.closing)
            ledger.lines.append(LedgerLine.model_validate(fields))
    return tuple(ledger.result() for ledger in ledgers.values())


def income_statement(balances: tuple[schemas.Balance, ...]) -> IncomeStatement:
    """Summarize movements for the caller's accounting period.

    Returns:
        Credit-positive income, debit-positive expenses and their difference.

    """
    ordered = _balances(balances)
    income, total_income = _rows(ordered, {"income"})
    expenses, total_expenses = _rows(ordered, {"expense"})
    unclassified, _ = _rows(ordered, {"unclassified"})
    return IncomeStatement(
        income=income,
        expenses=expenses,
        total_income=money.amount(total_income),
        total_expenses=money.amount(total_expenses),
        net_income=money.amount(total_income - total_expenses),
        unclassified=unclassified,
    )


def balance_sheet(balances: tuple[schemas.Balance, ...]) -> BalanceSheet:
    """Summarize inception-to-date balances.

    Returns:
        Assets, liabilities and equity including unclosed earnings, plus any imbalance.

    """
    ordered = _balances(balances)
    assets, total_assets = _rows(ordered, {"asset", "cash"})
    liabilities, total_liabilities = _rows(ordered, {"liability"})
    equity, total_equity = _rows(ordered, {"equity"})
    earnings = -sum(money.total_units(balance.net) for balance in ordered if balance.account.kind in {"income", "expense"})
    total_equity += earnings
    unclassified, _ = _rows(ordered, {"unclassified"})
    return BalanceSheet(
        assets=assets,
        liabilities=liabilities,
        equity=equity,
        total_assets=money.amount(total_assets),
        total_liabilities=money.amount(total_liabilities),
        total_equity=money.amount(total_equity),
        earnings=money.amount(earnings),
        difference=money.amount(total_assets - total_liabilities - total_equity),
        unclassified=unclassified,
    )


def cash_flow_statement(
    entries: tuple[schemas.Entry, ...],
    accounts: tuple[schemas.Account, ...],
    filters: schemas.ReportFilter,
    *,
    activities: Mapping[UUID, CashFlowActivity] | None = None,
) -> CashFlowStatement:
    """Classify net cash by counterpart kind.

    Returns:
        Cash movements by activity, with mixed entries left unclassified.

    Raises:
        ValueError: A cost center is set, an override is invalid or history is inconsistent.

    """
    if filters.cost_center is not None:
        msg = "Cash flow requires whole journals; cost-center filtering is not supported"
        raise ValueError(msg)
    ordered = _entries(entries, _source_id(accounts), filters.end)
    indexed = {account.id: account for account in accounts}
    activities = activities or {}
    if any(account_id not in indexed or indexed[account_id].kind == "cash" for account_id in activities):
        msg = "Activity overrides require known non-cash accounts"
        raise ValueError(msg)
    totals: dict[CashFlowActivity, int] = dict.fromkeys(_DEFAULT_ACTIVITIES.values(), 0)
    if any(activity not in totals for activity in activities.values()):
        msg = "Unknown cash flow activity"
        raise ValueError(msg)
    opening = 0
    lines = []
    for entry in ordered:
        cash = 0
        counterparts: set[CashFlowActivity] = set()
        for posting in entry.postings:
            account = indexed.get(posting.account_id)
            if account is None:
                msg = "Posting references an unknown account"
                raise ValueError(msg)
            units = money.units(posting.amount)
            if account.kind == "cash":
                cash += units
            elif units:
                counterparts.add(activities.get(account.id, _DEFAULT_ACTIVITIES[account.kind]))
        if filters.start is not None and entry.date < filters.start:
            opening += cash
            continue
        if not cash:
            continue
        activity: CashFlowActivity = next(iter(counterparts)) if len(counterparts) == 1 else "unclassified"
        totals[activity] += cash
        lines.append(
            CashFlowLine(entry_id=entry.id, date=entry.date, description=entry.description, activity=activity, amount=money.amount(cash)),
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


class _OpeningBalances(TypedDict, total=False):
    opening_balance: Decimal | str | int
    statement_opening: Decimal | str | int


def _closing_balances(
    postings: tuple[BookPosting, ...],
    statement: tuple[StatementLine, ...],
    *,
    opening_balance: Decimal | str | int = 0,
    statement_opening: Decimal | str | int = 0,
) -> tuple[int, int]:
    book = money.total_units(opening_balance) + sum(money.units(posting.amount) for posting in postings)
    bank = money.total_units(statement_opening) + sum(money.total_units(line.amount) for line in statement)
    return book, bank


def bank_reconciliation(
    entries: tuple[schemas.Entry, ...],
    account: schemas.Account,
    statement: tuple[StatementLine, ...],
    *,
    date_tolerance: int = 0,
    **openings: Unpack[_OpeningBalances],
) -> BankReconciliation:
    """Match mutually unique amounts within the date tolerance and any supplied reference.

    Returns:
        Matched pairs, outstanding items and the book-minus-statement closing difference.

    Raises:
        ValueError: The account is not cash, tolerance is invalid or input records conflict.

    """
    if account.kind != "cash":
        msg = "Bank reconciliation requires a cash account"
        raise ValueError(msg)
    if isinstance(date_tolerance, bool) or not isinstance(date_tolerance, int) or date_tolerance < 0:
        msg = "Date tolerance must be a nonnegative integer"
        raise ValueError(msg)
    if len({line.id for line in statement}) != len(statement):
        msg = "Duplicate statement line"
        raise ValueError(msg)
    ordered = _entries(entries, account.source_id)
    postings = tuple(
        BookPosting.model_validate(_posting_fields(entry, index))
        for entry in ordered
        for index, posting in enumerate(entry.postings)
        if posting.account_id == account.id
    )
    by_amount: defaultdict[Decimal, list[int]] = defaultdict(list)
    for index, posting in enumerate(postings):
        by_amount[posting.amount].append(index)
    candidates: list[int | None] = []
    uses = [0] * len(postings)
    for line in statement:
        candidate = None
        count = 0
        for index in by_amount.get(line.amount, ()):
            posting = postings[index]
            if abs((line.date - posting.date).days) <= date_tolerance and (line.reference is None or line.reference == posting.key):
                candidate = index
                count += 1
                uses[index] += 1
        candidates.append(candidate if count == 1 else None)
    unmatched_statement = []
    matched_postings = set()
    matches = []
    for line, index in zip(statement, candidates, strict=True):
        if index is None or uses[index] != 1:
            unmatched_statement.append(line)
            continue
        matches.append(BankMatch(statement=line, posting=postings[index]))
        matched_postings.add(index)
    book_closing, statement_closing = _closing_balances(postings, statement, **openings)
    return BankReconciliation(
        matches=tuple(matches),
        unmatched_statement=tuple(unmatched_statement),
        unmatched_postings=tuple(posting for index, posting in enumerate(postings) if index not in matched_postings),
        book_closing=money.amount(book_closing),
        statement_closing=money.amount(statement_closing),
        difference=money.amount(book_closing - statement_closing),
    )


def budget_vs_actual(balances: tuple[schemas.Balance, ...], budgets: tuple[Budget, ...]) -> tuple[BudgetActual, ...]:
    """Compare period movements and budgets by account.

    Returns:
        Actuals and signed variances, with no variance for missing budgets.

    Raises:
        ValueError: A budget account is duplicated or absent from the balances.

    """
    ordered = _balances(balances)
    indexed = {budget.account_id: money.total_units(budget.amount) for budget in budgets}
    if len(indexed) != len(budgets):
        msg = "Duplicate budget account"
        raise ValueError(msg)
    rows = []
    for balance in ordered:
        actual = _natural_units(balance)
        budget = indexed.pop(balance.account.id, None)
        rows.append(
            BudgetActual(
                account=balance.account,
                budget=None if budget is None else money.amount(budget),
                actual=money.amount(actual),
                variance=None if budget is None else money.amount(actual - budget),
            ),
        )
    if indexed:
        msg = "Budget references an unknown account"
        raise ValueError(msg)
    return tuple(rows)
