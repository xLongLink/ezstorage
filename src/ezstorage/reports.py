from uuid import UUID
from typing import Literal
from decimal import Decimal
from datetime import date
from ezstorage import money, schemas
from collections.abc import Mapping
from ezstorage.money import total_units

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


def _accounts(accounts: tuple[schemas.Account, ...]) -> dict[UUID, schemas.Account]:
    indexed = {account.id: account for account in accounts}
    if len(indexed) != len(accounts):
        raise ValueError("Duplicate account")
    if len({account.ledger_id for account in accounts}) > 1:
        raise ValueError("Reports require one ledger")
    return indexed


def _entries(entries: tuple[schemas.Entry, ...], ledger_id: UUID | None) -> tuple[schemas.Entry, ...]:
    if len({entry.id for entry in entries}) != len(entries):
        raise ValueError("Duplicate entry")
    if any(entry.ledger_id != ledger_id for entry in entries):
        raise ValueError("Entries and accounts must belong to one ledger")
    return tuple(sorted(entries, key=lambda entry: (entry.date, entry.recorded_at, entry.id)))


def _balances(balances: tuple[schemas.Balance, ...]) -> tuple[schemas.Balance, ...]:
    _accounts(tuple(balance.account for balance in balances))
    return tuple(sorted(balances, key=lambda balance: (balance.account.code, balance.account.id)))


def _rows(balances: tuple[schemas.Balance, ...], kinds: set[str], sign: int = 1) -> tuple[AccountAmount, ...]:
    return tuple(
        AccountAmount(account=balance.account, amount=money.amount(sign * total_units(balance.net)))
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


def general_ledger(
    entries: tuple[schemas.Entry, ...], accounts: tuple[schemas.Account, ...], filters: schemas.ReportFilter
) -> tuple[AccountLedger, ...]:
    """Build account ledgers from complete history through the inclusive end."""
    indexed = _accounts(accounts)
    ordered = _entries(entries, accounts[0].ledger_id if accounts else None)
    opening = dict.fromkeys(indexed, 0)
    running = dict.fromkeys(indexed, 0)
    debits = dict.fromkeys(indexed, 0)
    credit_totals = dict.fromkeys(indexed, 0)
    lines: dict[UUID, list[LedgerLine]] = {account_id: [] for account_id in indexed}
    for entry in ordered:
        if entry.date > filters.end:
            continue
        for index, posting in enumerate(entry.postings):
            if posting.account_id not in indexed:
                raise ValueError("Posting references an unknown account")
            if filters.cost_center is not None and posting.cost_center != filters.cost_center:
                continue
            units = money.units(posting.amount)
            account_id = posting.account_id
            running[account_id] += units
            if filters.start is not None and entry.date < filters.start:
                opening[account_id] += units
                continue
            debits[account_id] += max(units, 0)
            credit_totals[account_id] += max(-units, 0)
            lines[account_id].append(LedgerLine(**_posting(entry, index).model_dump(), balance=money.amount(running[account_id])))
    return tuple(
        AccountLedger(
            account=account,
            opening=money.amount(opening[account.id]),
            lines=tuple(lines[account.id]),
            debit=money.amount(debits[account.id]),
            credit=money.amount(credit_totals[account.id]),
            closing=money.amount(running[account.id]),
        )
        for account in sorted(accounts, key=lambda account: (account.code, account.id))
    )


def income_statement(balances: tuple[schemas.Balance, ...]) -> IncomeStatement:
    """Summarize period movements; callers select the accounting period."""
    balances = _balances(balances)
    income = _rows(balances, {"income"}, -1)
    expenses = _rows(balances, {"expense"})
    total_income = _total(income)
    total_expenses = _total(expenses)
    return IncomeStatement(
        income=income,
        expenses=expenses,
        total_income=money.amount(total_income),
        total_expenses=money.amount(total_expenses),
        net_income=money.amount(total_income - total_expenses),
        unclassified=_rows(balances, {"unclassified"}),
    )


def balance_sheet(balances: tuple[schemas.Balance, ...]) -> BalanceSheet:
    """Summarize inception-to-date balances, retaining unclosed income in equity."""
    balances = _balances(balances)
    assets = _rows(balances, {"asset", "cash"})
    liabilities = _rows(balances, {"liability"}, -1)
    equity = _rows(balances, {"equity"}, -1)
    earnings = -sum(total_units(balance.net) for balance in balances if balance.account.kind in {"income", "expense"})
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
        unclassified=_rows(balances, {"unclassified"}),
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
    indexed = _accounts(accounts)
    ordered = _entries(entries, accounts[0].ledger_id if accounts else None)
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
    if any(activity not in set(defaults.values()) for activity in activities.values()):
        raise ValueError("Unknown cash flow activity")
    totals: dict[CashFlowActivity, int] = dict.fromkeys(defaults.values(), 0)
    opening = 0
    lines = []
    for entry in ordered:
        if entry.date > filters.end:
            continue
        cash = 0
        counterparts: set[CashFlowActivity] = set()
        for posting in entry.postings:
            if posting.account_id not in indexed:
                raise ValueError("Posting references an unknown account")
            account = indexed[posting.account_id]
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
    candidates = [
        tuple(
            index
            for index in by_amount.get(line.amount, ())
            if abs((line.date - postings[index].date).days) <= date_tolerance
            and (line.reference is None or line.reference == postings[index].key)
        )
        for line in statement
    ]
    uses = [0] * len(postings)
    for indices in candidates:
        for index in indices:
            uses[index] += 1
    matched_statement = set()
    matched_postings = set()
    matches = []
    for index, indices in enumerate(candidates):
        if len(indices) == 1 and uses[indices[0]] == 1:
            posting_index = indices[0]
            matches.append(BankMatch(statement=statement[index], posting=postings[posting_index]))
            matched_statement.add(index)
            matched_postings.add(posting_index)
    book_closing = total_units(opening_balance) + sum(money.units(posting.amount) for posting in postings)
    statement_closing = total_units(statement_opening) + sum(total_units(line.amount) for line in statement)
    return BankReconciliation(
        matches=tuple(matches),
        unmatched_statement=tuple(line for index, line in enumerate(statement) if index not in matched_statement),
        unmatched_postings=tuple(posting for index, posting in enumerate(postings) if index not in matched_postings),
        book_closing=money.amount(book_closing),
        statement_closing=money.amount(statement_closing),
        difference=money.amount(book_closing - statement_closing),
    )


def budget_vs_actual(balances: tuple[schemas.Balance, ...], budgets: tuple[Budget, ...]) -> tuple[BudgetActual, ...]:
    """Compare period movements and budgets by account without assuming missing budgets are zero."""
    balances = _balances(balances)
    indexed = {budget.account_id: total_units(budget.amount) for budget in budgets}
    if len(indexed) != len(budgets):
        raise ValueError("Duplicate budget account")
    if indexed.keys() - {balance.account.id for balance in balances}:
        raise ValueError("Budget references an unknown account")
    rows = []
    for balance in balances:
        sign = -1 if balance.account.kind in {"income", "liability", "equity"} else 1
        actual = sign * total_units(balance.net)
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
