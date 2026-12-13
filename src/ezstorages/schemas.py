from __future__ import annotations

from uuid import UUID, uuid4
from typing import Literal, Annotated, TypedDict
from decimal import Decimal
from datetime import UTC, date, datetime
from pydantic import Field, BaseModel, ConfigDict, AfterValidator, BeforeValidator, StringConstraints, model_validator
from ezstorages import money

Text = Annotated[str, Field(min_length=1, max_length=255)]
Actor = Annotated[str, StringConstraints(strip_whitespace=False)]
Currency = Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
AccountKind = Literal["asset", "cash", "liability", "equity", "income", "expense", "unclassified"]
Amount = Annotated[Decimal, BeforeValidator(money.decimal)]
RecordedAt = Annotated[datetime, AfterValidator(lambda value: value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC))]


class Schema(BaseModel):
    """Keep public accounting values immutable and reject unknown fields."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True, from_attributes=True)


class AccountConfig(Schema):
    """Define a ledger-local account."""

    id: UUID = Field(default_factory=uuid4)
    code: Text
    name: Text | None = None
    kind: AccountKind = "unclassified"


class Account(AccountConfig):
    """Expose account ownership."""

    source_id: UUID


class Posting(Schema):
    """Describe one debit-positive or credit-negative journal line."""

    account_id: UUID
    amount: Amount
    cost_center: Text | None = None
    currency: Currency | None = None
    foreign_amount: Amount | None = None

    @model_validator(mode="after")
    def validate_currency(self) -> Posting:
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


class JournalHeader(TypedDict):
    """Identify a journal supplied as keyword arguments."""

    date: date
    key: str
    description: str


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
    cost_center: Text | None = None

    @model_validator(mode="after")
    def dates(self) -> ReportFilter:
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
