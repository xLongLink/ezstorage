from uuid import UUID, uuid4
from typing import Self, Annotated
from decimal import Decimal
from datetime import date
from pydantic import Field, BaseModel, ConfigDict, model_validator
from ezstorages import money
from ezstorages.types import Text, Actor, Amount, Currency, RecordedAt


class Schema(BaseModel):
    """Keep public accounting values immutable and reject unknown fields."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True, from_attributes=True)


class Account(Schema):
    """Identify a bookkeeping account and the books it belongs to."""

    source_id: UUID
    id: UUID = Field(default_factory=uuid4)
    code: Text
    name: Text | None = None


class Posting(Schema):
    """Describe one debit-positive or credit-negative journal line."""

    account_id: UUID
    amount: Amount
    currency: Currency | None = None
    foreign_amount: Amount | None = None

    @model_validator(mode="after")
    def validate_currency(self) -> Self:
        """Tie the source amount to its currency and direction.

        Returns:
            The validated posting.

        Raises:
            ValueError: Source fields are incomplete, zero or inconsistent with the base amount.

        """
        if (self.currency is None) != (self.foreign_amount is None):
            msg = "Supply both currency and foreign_amount"
            raise ValueError(msg)
        if self.foreign_amount is not None:
            units = money.units(self.foreign_amount)
            if not units or (units < 0) != (self.amount < 0):
                msg = "Foreign amount must be nonzero and match the base amount sign"
                raise ValueError(msg)
        return self


class Journal(Schema):
    """Describe an explicit posting request and its idempotency identity."""

    date: date
    description: Annotated[str, Field(min_length=1, max_length=4000)]
    key: Text
    postings: Annotated[tuple[Posting, ...], Field(min_length=2, max_length=10000)]


class Entry(Journal):
    """Expose a posted journal without persistence-model access."""

    id: UUID
    source_id: UUID
    reversal_of: UUID | None = None
    recorded_at: RecordedAt
    actor: Actor


class ReportFilter(Schema):
    """Select inclusive reporting dates."""

    start: date | None = None
    end: date = date.max

    @model_validator(mode="after")
    def dates(self) -> Self:
        """Check the inclusive reporting range.

        Returns:
            The validated filter.

        Raises:
            ValueError: The start date follows the end date.

        """
        if self.start is not None and self.start > self.end:
            msg = "Report start must not exceed end"
            raise ValueError(msg)
        return self


class ClosedPeriod(Schema):
    """Record an inclusive posting lock and its author."""

    start: date
    end: date
    actor: Actor
    recorded_at: RecordedAt


class Balance(Schema):
    """Report gross movements and debit-minus-credit net."""

    account: Account
    debit: Decimal
    credit: Decimal
    net: Decimal
