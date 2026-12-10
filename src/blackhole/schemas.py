from __future__ import annotations

from enum import StrEnum
from uuid import UUID, uuid4
from typing import Annotated
from decimal import Decimal
from datetime import UTC, date, datetime
from pydantic import Field, BaseModel, ConfigDict, AfterValidator, BeforeValidator, model_validator
from blackhole import money

Text = Annotated[str, Field(min_length=1, max_length=255)]
Amount = Annotated[Decimal, BeforeValidator(money.decimal)]


def utc_timestamp(value: datetime) -> datetime:
    """Normalize persisted recording times to explicit UTC."""
    # SQLite returns naive values for columns that contain UTC timestamps.
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


Timestamp = Annotated[datetime, AfterValidator(utc_timestamp)]


class Schema(BaseModel):
    """Keep public accounting values immutable and reject unknown fields."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True, from_attributes=True)


class AccountType(StrEnum):
    """Classify accounts under the five fundamental accounting categories."""

    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


class LedgerConfig(Schema):
    """Define ledger identity, application scope, and functional currency."""

    id: UUID = Field(default_factory=uuid4)
    name: Text
    scope: Text
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    scale: Annotated[int, Field(strict=True, ge=0, le=9)] = 2


class AccountConfig(Schema):
    """Define a ledger-local account with fixed classification."""

    id: UUID = Field(default_factory=uuid4)
    code: Text
    name: Text
    kind: AccountType


class Account(AccountConfig):
    """Expose account ownership and current posting eligibility."""

    active: bool = True
    ledger_id: UUID


class Posting(Schema):
    """Describe one debit-positive or credit-negative journal line."""

    account_id: UUID
    amount: Amount
    reference: Text | None = None


class Journal(Schema):
    """Describe an explicit posting request and its idempotency identity."""

    date: date
    description: Annotated[str, Field(min_length=1, max_length=4000)]
    key: Text
    postings: Annotated[tuple[Posting, ...], Field(min_length=2, max_length=10000)]
    reference: Text | None = None
    corrects_id: UUID | None = None


class Entry(Schema):
    """Expose a posted journal without persistence-model access."""

    id: UUID
    ledger_id: UUID
    date: date
    description: str
    key: str
    postings: tuple[Posting, ...]
    recorded_at: Timestamp
    actor: str
    reference: str | None = None
    corrects_id: UUID | None = None
    reverses_id: UUID | None = None


class ReportFilter(Schema):
    """Select inclusive dates and an optional account."""

    start: date | None = None
    end: date
    account_id: UUID | None = None

    @model_validator(mode="after")
    def dates(self) -> ReportFilter:
        """Reject inverted reporting ranges."""
        if self.start is not None and self.start > self.end:
            raise ValueError("Report start must not exceed end")
        return self


class Balance(Schema):
    """Report gross movements, debit-minus-credit net, and normal balance."""

    account: Account
    debit: Decimal
    credit: Decimal
    net: Decimal
    normal: Decimal


class TrialBalance(Schema):
    """Report direct account movements and ledger-wide debit-credit difference."""

    rows: tuple[Balance, ...]
    debit: Decimal
    credit: Decimal
    difference: Decimal
