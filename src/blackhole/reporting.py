from uuid import UUID
from blackhole import money, schemas
from dataclasses import dataclass
from collections.abc import Iterable


@dataclass
class Totals:
    """Accumulate unbounded debit and credit units without Decimal arithmetic."""

    debit: int = 0
    credit: int = 0


def trial_balance(accounts: tuple[schemas.Account, ...], postings: Iterable[tuple[UUID, int]]) -> schemas.TrialBalance:
    """Accumulate direct account movements and ledger-wide totals."""
    totals = {account.id: Totals() for account in accounts}
    for account_id, value in postings:
        total = totals[account_id]
        if value > 0:
            total.debit += value
        else:
            total.credit -= value
    debit = credit = 0
    rows = []
    for account in accounts:
        total = totals[account.id]
        debit += total.debit
        credit += total.credit
        rows.append(
            schemas.Balance(
                account=account,
                debit=money.amount(total.debit),
                credit=money.amount(total.credit),
                net=money.amount(total.debit - total.credit),
            )
        )
    return schemas.TrialBalance(rows=tuple(rows), debit=money.amount(debit), credit=money.amount(credit))
