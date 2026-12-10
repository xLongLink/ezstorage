from uuid import UUID
from blackhole import money, schemas, exceptions
from dataclasses import dataclass
from collections.abc import Iterator


@dataclass
class Totals:
    """Accumulate unbounded debit and credit units without Decimal arithmetic."""

    debit: int = 0
    credit: int = 0

    @property
    def net(self) -> int:
        """Debit-minus-credit units."""
        return self.debit - self.credit


@dataclass(frozen=True)
class Snapshot:
    """Calculate reports from one ledger read, without database access."""

    scale: int
    accounts: dict[UUID, schemas.Account]
    entries: tuple[schemas.Entry, ...]

    def selected(self, filters: schemas.ReportFilter) -> set[UUID]:
        """Require a ledger-local account when narrowing a report."""
        if filters.account_id is None:
            return set(self.accounts)
        if filters.account_id not in self.accounts:
            raise exceptions.AccountingError("Report account not found")
        return {filters.account_id}

    def _movements(self, filters: schemas.ReportFilter, selected: set[UUID]) -> Iterator[tuple[UUID, int]]:
        for entry in self.entries:
            if entry.date > filters.end or (filters.start is not None and entry.date < filters.start):
                continue
            for posting in entry.postings:
                if posting.account_id in selected:
                    yield posting.account_id, money.units(posting.amount, self.scale)

    def totals(self, filters: schemas.ReportFilter) -> dict[UUID, Totals]:
        """Accumulate matching direct-account movements over inclusive dates."""
        selected = self.selected(filters)
        totals = {account_id: Totals() for account_id in selected}
        for account_id, value in self._movements(filters, selected):
            if value > 0:
                totals[account_id].debit += value
            else:
                totals[account_id].credit -= value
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
            and any(posting.account_id in selected for posting in entry.postings)
        )

    def trial_balance(self, filters: schemas.ReportFilter) -> schemas.TrialBalance:
        """Report direct account totals and their debit-credit difference."""
        totals = self.totals(filters)
        debit = sum(total.debit for total in totals.values())
        credit = sum(total.credit for total in totals.values())
        return schemas.TrialBalance(
            rows=tuple(self.row(account, totals[account.id]) for account in self.accounts.values() if account.id in totals),
            debit=money.amount(debit, self.scale),
            credit=money.amount(credit, self.scale),
            difference=money.amount(debit - credit, self.scale),
        )

    def balance(self, account_id: UUID, filters: schemas.ReportFilter) -> schemas.Balance:
        """Report the selected account's movements using integer units."""
        account = self.accounts.get(account_id)
        if account is None:
            raise exceptions.AccountingError("Account not found")
        totals = self.totals(filters.model_copy(update={"account_id": account_id}))
        return self.row(account, totals[account_id])
