from uuid import UUID
from datetime import date
from blackhole import money, schemas, exceptions
from dataclasses import dataclass


@dataclass
class Totals:
    """Accumulate unbounded debit and credit units without Decimal arithmetic."""

    debit: int = 0
    credit: int = 0

    @property
    def net(self) -> int:
        """Debit-minus-credit units."""
        return self.debit - self.credit


def matches(posting: schemas.Posting, filters: schemas.ReportFilter, accounts: set[UUID]) -> bool:
    """Select individual lines using account membership and exact dimensions."""
    return posting.account_id in accounts and all(dimension in posting.dimensions for dimension in filters.dimensions)


@dataclass(frozen=True)
class Snapshot:
    """Calculate reports from one ledger read, without database access."""

    scale: int
    accounts: tuple[schemas.Account, ...]
    entries: tuple[schemas.Entry, ...]

    def selected(self, filters: schemas.ReportFilter) -> set[UUID]:
        """Resolve an account filter into its selected hierarchy."""
        if filters.account_id is None:
            return {account.id for account in self.accounts}
        if not any(account.id == filters.account_id for account in self.accounts):
            raise exceptions.AccountingError("Report account not found")
        selected = {filters.account_id}
        if not filters.descendants:
            return selected
        children: dict[UUID | None, list[UUID]] = {}
        for account in self.accounts:
            children.setdefault(account.parent_id, []).append(account.id)
        pending = [filters.account_id]
        while pending:
            for child in children.get(pending.pop(), ()):
                if child not in selected:
                    selected.add(child)
                    pending.append(child)
        return selected

    def totals(self, filters: schemas.ReportFilter) -> dict[UUID, Totals]:
        """Accumulate matching direct-account movements over inclusive dates."""
        selected = self.selected(filters)
        totals = {account_id: Totals() for account_id in selected}
        for entry in self.entries:
            if entry.date > filters.end or (filters.start is not None and entry.date < filters.start):
                continue
            for posting in entry.postings:
                if not matches(posting, filters, selected):
                    continue
                value = money.units(posting.amount, self.scale)
                if value > 0:
                    totals[posting.account_id].debit += value
                else:
                    totals[posting.account_id].credit -= value
        return totals

    def row(self, account: schemas.Account, totals: Totals) -> schemas.Balance:
        """Convert accumulated units into a signed account report row."""
        normal = totals.net if account.kind in {schemas.AccountType.ASSET, schemas.AccountType.EXPENSE} else -totals.net
        return schemas.Balance(
            account=account,
            debit=money.amount(totals.debit, self.scale),
            credit=money.amount(totals.credit, self.scale),
            net=money.amount(totals.net, self.scale),
            normal=money.amount(normal, self.scale),
        )

    def journal(self, filters: schemas.ReportFilter) -> tuple[schemas.Entry, ...]:
        """Return complete journals containing at least one matching line."""
        selected = self.selected(filters)
        return tuple(
            entry
            for entry in self.entries
            if (filters.start is None or entry.date >= filters.start)
            and entry.date <= filters.end
            and any(matches(posting, filters, selected) for posting in entry.postings)
        )

    def trial_balance(self, filters: schemas.ReportFilter) -> schemas.TrialBalance:
        """Report direct account totals without hierarchy double-counting."""
        totals = self.totals(filters)
        debit = sum(total.debit for total in totals.values())
        credit = sum(total.credit for total in totals.values())
        return schemas.TrialBalance(
            rows=tuple(self.row(account, totals[account.id]) for account in self.accounts if account.id in totals),
            debit=money.amount(debit, self.scale),
            credit=money.amount(credit, self.scale),
            difference=money.amount(debit - credit, self.scale),
        )

    def balance(self, account_id: UUID, filters: schemas.ReportFilter) -> schemas.Balance:
        """Roll up the selected account hierarchy using integer units."""
        account = next((account for account in self.accounts if account.id == account_id), None)
        if account is None:
            raise exceptions.AccountingError("Account not found")
        totals = self.totals(filters.model_copy(update={"account_id": account_id}))
        combined = Totals(debit=sum(total.debit for total in totals.values()), credit=sum(total.credit for total in totals.values()))
        return self.row(account, combined)

    def classifications(self, filters: schemas.ReportFilter) -> dict[schemas.AccountType, int]:
        """Group direct account movements by fundamental accounting class."""
        totals = self.totals(filters)
        classifications = dict.fromkeys(schemas.AccountType, 0)
        for account in self.accounts:
            if account.id in totals:
                classifications[account.kind] += totals[account.id].net
        return classifications

    def income_statement(self, filters: schemas.ReportFilter) -> schemas.IncomeStatement:
        """Calculate selected revenue, expenses, and net profit."""
        totals = self.classifications(filters)
        revenue = -totals[schemas.AccountType.REVENUE]
        expenses = totals[schemas.AccountType.EXPENSE]
        return schemas.IncomeStatement(
            revenue=money.amount(revenue, self.scale),
            expenses=money.amount(expenses, self.scale),
            profit=money.amount(revenue - expenses, self.scale),
        )

    def balance_sheet(self, filters: schemas.ReportFilter, *, fiscal_start: date) -> schemas.BalanceSheet:
        """Include current and prior unclosed earnings in cumulative equity."""
        if filters.start is not None:
            raise exceptions.AccountingError("Balance sheet is cumulative; omit filter start")
        if fiscal_start > filters.end:
            raise exceptions.AccountingError("Fiscal start must not follow report end")
        totals = self.classifications(filters)
        current = self.classifications(filters.model_copy(update={"start": fiscal_start}))
        profit = -current[schemas.AccountType.REVENUE] - current[schemas.AccountType.EXPENSE]
        # Period locking does not transfer nominal balances: unclosed earnings remain in equity.
        earnings = -totals[schemas.AccountType.REVENUE] - totals[schemas.AccountType.EXPENSE]
        assets = totals[schemas.AccountType.ASSET]
        liabilities = -totals[schemas.AccountType.LIABILITY]
        contributed = -totals[schemas.AccountType.EQUITY]
        equity = contributed + earnings
        return schemas.BalanceSheet(
            assets=money.amount(assets, self.scale),
            liabilities=money.amount(liabilities, self.scale),
            contributed_equity=money.amount(contributed, self.scale),
            prior_earnings=money.amount(earnings - profit, self.scale),
            current_profit=money.amount(profit, self.scale),
            equity=money.amount(equity, self.scale),
            difference=money.amount(assets - liabilities - equity, self.scale),
        )

    def general_ledger(self, account_id: UUID, filters: schemas.ReportFilter) -> schemas.GeneralLedger:
        """Separate opening units from selected journal movements."""
        selected = self.selected(filters.model_copy(update={"account_id": account_id}))
        opening = closing = 0
        movements = []
        for entry in self.entries:
            if entry.date > filters.end:
                continue
            matching = tuple(posting for posting in entry.postings if matches(posting, filters, selected))
            if not matching:
                continue
            value = sum(money.units(posting.amount, self.scale) for posting in matching)
            closing += value
            if filters.start is not None and entry.date < filters.start:
                opening += value
            else:
                movements.append(entry)
        return schemas.GeneralLedger(
            account_id=account_id,
            opening=money.amount(opening, self.scale),
            entries=tuple(movements),
            closing=money.amount(closing, self.scale),
        )
