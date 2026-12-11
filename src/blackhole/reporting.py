from uuid import UUID
from blackhole import money, schemas, exceptions
from dataclasses import dataclass


@dataclass
class Totals:
    """Accumulate unbounded debit and credit units without Decimal arithmetic."""

    debit: int = 0
    credit: int = 0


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

    def trial_balance(self, filters: schemas.ReportFilter) -> schemas.TrialBalance:
        """Accumulate direct account movements and their debit-credit difference."""
        selected = self.selected(filters)
        totals = {account_id: Totals() for account_id in selected}
        for entry in self.entries:
            if entry.date > filters.end or (filters.start is not None and entry.date < filters.start):
                continue
            for posting in entry.postings:
                if posting.account_id not in totals:
                    continue
                total = totals[posting.account_id]
                value = money.units(posting.amount, self.scale)
                if value > 0:
                    total.debit += value
                else:
                    total.credit -= value
        debit = credit = 0
        rows = []
        for account in self.accounts.values():
            if account.id not in totals:
                continue
            total = totals[account.id]
            debit += total.debit
            credit += total.credit
            rows.append(
                schemas.Balance(
                    account=account,
                    debit=money.amount(total.debit, self.scale),
                    credit=money.amount(total.credit, self.scale),
                    net=money.amount(total.debit - total.credit, self.scale),
                )
            )
        return schemas.TrialBalance(
            rows=tuple(rows),
            debit=money.amount(debit, self.scale),
            credit=money.amount(credit, self.scale),
            difference=money.amount(debit - credit, self.scale),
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
