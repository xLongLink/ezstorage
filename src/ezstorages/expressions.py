import datetime as dt
from decimal import Decimal
from itertools import chain
from ezstorages import schemas
from dataclasses import field, replace, dataclass
from ezstorages.types import DateInput, AccountCode, AmountInput, major_units


def _same_ledger(left: object, right: object) -> None:
    if left is not right:
        msg = "All accounts and the transaction must belong to the same ledger"
        raise ValueError(msg)


@dataclass(frozen=True, slots=True)
class Transaction:
    """Hold a pending entry with debit lines first."""

    ledger: object = field(repr=False)
    postings: tuple[tuple[str, Decimal], ...]
    date: DateInput | None = None

    def __matmul__(self, date: DateInput) -> "Transaction":
        """Set the accounting date.

        Returns:
            A dated copy of this transaction.

        """
        return replace(self, date=date)

    def date_for(self, ledger: object, date: DateInput | None) -> DateInput:
        """Check ownership and resolve the accounting date.

        Returns:
            The specified date or today's local date.

        Raises:
            ValueError: Both the expression and the caller supply a date.

        """
        _same_ledger(self.ledger, ledger)
        if date is not None and self.date is not None:
            msg = "Specify the transaction date only once"
            raise ValueError(msg)
        if date is not None:
            return date
        return self.date if self.date is not None else dt.date.today()  # ruff: ignore[call-date-today]


@dataclass(frozen=True, slots=True)
class Account[T]:
    """Reference an account on a particular ledger."""

    ledger: T = field(repr=False)
    code: AccountCode

    def __call__(self, amount: AmountInput) -> "Allocation":
        """Assign a positive amount in major units to this account.

        Returns:
            An allocation in minor units.

        Raises:
            ValueError: The amount is not positive.

        """
        line = schemas.Posting.from_amount(self.code, amount)
        if line.amount < 0:
            msg = "Allocation amount must be positive"
            raise ValueError(msg)
        return Allocation(self.ledger, (line,))

    def __rshift__(self, debit: "Allocation") -> Transaction:
        """Credit this account for the debit total.

        Returns:
            An unrecorded transaction.

        Raises:
            TypeError: Neither account specifies an amount.

        """
        if not isinstance(debit, Allocation):
            msg = "Specify an amount on at least one side"
            raise TypeError(msg)
        return self(debit.total) >> debit


@dataclass(frozen=True, slots=True)
class Allocation:
    """Group positive amounts on one side of an entry."""

    ledger: object = field(repr=False)
    lines: tuple[schemas.Posting, ...]

    @property
    def total(self) -> Decimal:
        """Sum of the individually rounded amounts."""
        return major_units(sum(line.amount for line in self.lines))

    def __add__(self, other: "Allocation") -> "Allocation":
        """Combine allocations on the same side.

        Returns:
            Both groups in the supplied order.

        """
        _same_ledger(self.ledger, other.ledger)
        return Allocation(self.ledger, self.lines + other.lines)

    def __rshift__(self, debit: "Allocation | Account[object]") -> Transaction:
        """Credit these accounts and debit the right side.

        Returns:
            An unrecorded transaction.

        Raises:
            ValueError: Totals differ or an account appears on both sides.

        """
        _same_ledger(self.ledger, debit.ledger)
        if isinstance(debit, Account):
            debit = debit(self.total)
        elif self.total != debit.total:
            msg = "Debit and credit totals must match"
            raise ValueError(msg)
        credit_codes = {line.account for line in self.lines}
        if any(line.account in credit_codes for line in debit.lines):
            msg = "Debits and credits require distinct accounts"
            raise ValueError(msg)
        positive = ((line.account, major_units(line.amount)) for line in debit.lines)
        negative = ((line.account, major_units(-line.amount)) for line in self.lines)
        return Transaction(self.ledger, tuple(chain(positive, negative)))
