from uuid import UUID
from typing import Literal, TypedDict, get_args
from decimal import Decimal
from datetime import date
from ezstorages import money, schemas
from collections import defaultdict
from dataclasses import field, dataclass
from collections.abc import Mapping, Iterable, Sequence

CashFlowActivity = Literal["operating", "investing", "financing", "unclassified"]

_UNKNOWN_ACCOUNT = "Posting references an unknown account"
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
        if source_id is None:
            source_id = account.source_id
        elif account.source_id != source_id:
            msg = "Reports require one ledger"
            raise ValueError(msg)
        seen.add(account.id)
    return source_id


def _entries(entries: tuple[schemas.Entry, ...], source_id: UUID | None, end: date = date.max) -> Sequence[schemas.Entry]:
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


class _PostingFields(TypedDict):
    entry_id: UUID
    posting_index: int
    date: date
    key: str
    description: str
    amount: Decimal
    cost_center: str | None


def _posting_fields(entry: schemas.Entry, index: int, posting: schemas.Posting) -> _PostingFields:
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
            fields = _posting_fields(entry, index, posting)
            ledger.lines.append(LedgerLine(**fields, balance=money.amount(ledger.closing)))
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
    classifications = {account.id: None if account.kind == "cash" else _DEFAULT_ACTIVITIES[account.kind] for account in accounts}
    totals: dict[CashFlowActivity, int] = dict.fromkeys(get_args(CashFlowActivity), 0)
    if activities:
        if any(classifications.get(account_id) is None for account_id in activities):
            msg = "Activity overrides require known non-cash accounts"
            raise ValueError(msg)
        if any(activity not in totals for activity in activities.values()):
            msg = "Unknown cash flow activity"
            raise ValueError(msg)
        classifications.update(activities)
    opening = 0
    lines = []
    for entry in ordered:
        before_period = filters.start is not None and entry.date < filters.start
        cash = 0
        counterparts: set[CashFlowActivity] = set()
        for posting in entry.postings:
            if posting.account_id not in classifications:
                raise ValueError(_UNKNOWN_ACCOUNT)
            classification = classifications[posting.account_id]
            units = money.units(posting.amount)
            if classification is None:
                cash += units
            elif not before_period and units:
                counterparts.add(classification)
        if before_period:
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


def _unique_matches(postings: tuple[BookPosting, ...], statement: tuple[StatementLine, ...], date_tolerance: int) -> dict[str, int]:
    by_amount: defaultdict[Decimal, list[int]] = defaultdict(list)
    for index, posting in enumerate(postings):
        by_amount[posting.amount].append(index)
    candidates = {}
    uses = [0] * len(postings)
    for line in statement:
        candidate = 0
        count = 0
        for index in by_amount.get(line.amount, ()):
            posting = postings[index]
            if line.reference is not None and line.reference != posting.key:
                continue
            if abs((line.date - posting.date).days) > date_tolerance:
                continue
            count += 1
            candidate = index
            uses[index] += 1
        if count == 1:
            candidates[line.id] = candidate
    return {line_id: index for line_id, index in candidates.items() if uses[index] == 1}


def bank_reconciliation(  # ruff: ignore[too-many-arguments]
    entries: tuple[schemas.Entry, ...],
    account: schemas.Account,
    statement: tuple[StatementLine, ...],
    *,
    date_tolerance: int = 0,
    opening_balance: money.DecimalInput = 0,
    statement_opening: money.DecimalInput = 0,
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
        BookPosting(**_posting_fields(entry, index, posting))
        for entry in ordered
        for index, posting in enumerate(entry.postings)
        if posting.account_id == account.id
    )
    indices = _unique_matches(postings, statement, date_tolerance)
    matched_postings = set(indices.values())
    book_closing = money.total_units(opening_balance)
    unmatched_postings = []
    for index, posting in enumerate(postings):
        book_closing += money.units(posting.amount)
        if index not in matched_postings:
            unmatched_postings.append(posting)
    statement_closing = money.total_units(statement_opening)
    matches = []
    unmatched = []
    for line in statement:
        statement_closing += money.total_units(line.amount)
        index = indices.get(line.id)
        if index is None:
            unmatched.append(line)
        else:
            matches.append(BankMatch(statement=line, posting=postings[index]))
    return BankReconciliation(
        matches=tuple(matches),
        unmatched_statement=tuple(unmatched),
        unmatched_postings=tuple(unmatched_postings),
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
        budget_units = indexed.pop(balance.account.id, None)
        budget = variance = None
        if budget_units is not None:
            budget = money.amount(budget_units)
            variance = money.amount(actual - budget_units)
        rows.append(BudgetActual(account=balance.account, budget=budget, actual=money.amount(actual), variance=variance))
    if indexed:
        msg = "Budget references an unknown account"
        raise ValueError(msg)
    return tuple(rows)
