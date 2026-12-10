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


class Dimension(Schema):
    """Associate a posting with an application-defined category value."""

    key: Text
    value: Text


def unique_dimensions(value: tuple[Dimension, ...]) -> tuple[Dimension, ...]:
    """Reject ambiguous keys and establish deterministic dimension ordering."""
    if len({item.key for item in value}) != len(value):
        raise ValueError("Dimension keys must be unique")
    return tuple(sorted(value, key=lambda item: item.key))


Dimensions = Annotated[tuple[Dimension, ...], AfterValidator(unique_dimensions)]


class LedgerConfig(Schema):
    """Define ledger identity, application scope, and functional currency."""

    id: UUID = Field(default_factory=uuid4)
    name: Text
    scope: Text
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    scale: Annotated[int, Field(strict=True, ge=0, le=9)] = 2


class AccountConfig(Schema):
    """Define a fixed account classification and optional non-postable parent."""

    id: UUID = Field(default_factory=uuid4)
    code: Text
    name: Text
    kind: AccountType
    parent_id: UUID | None = None
    postable: bool = True


class Account(AccountConfig):
    """Expose account ownership and current posting eligibility."""

    active: bool = True
    ledger_id: UUID


class PeriodConfig(Schema):
    """Define inclusive accounting dates within an application-named fiscal year."""

    id: UUID = Field(default_factory=uuid4)
    name: Text
    fiscal_year: Text
    start: date
    end: date

    @model_validator(mode="after")
    def dates(self) -> PeriodConfig:
        """Reject inverted accounting periods."""
        if self.start > self.end:
            raise ValueError("Period start must not exceed end")
        return self


class Period(PeriodConfig):
    """Expose a period's ledger and original closing provenance."""

    ledger_id: UUID
    closed_at: Timestamp | None = None
    closed_by: str | None = None


class Posting(Schema):
    """Describe one debit-positive or credit-negative journal line."""

    account_id: UUID
    amount: Amount
    dimensions: Dimensions = ()
    reference: Text | None = None


class Journal(Schema):
    """Describe an explicit posting request and its idempotency identity."""

    date: date
    description: Annotated[str, Field(min_length=1, max_length=4000)]
    key: Text
    postings: Annotated[tuple[Posting, ...], Field(min_length=2, max_length=10000)]
    dimensions: Dimensions = ()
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
    """Select inclusive dates, account hierarchy, and exact posting dimensions."""

    start: date | None = None
    end: date
    dimensions: Dimensions = ()
    account_id: UUID | None = None
    descendants: bool = True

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


class IncomeStatement(Schema):
    """Report selected revenue, expenses, and their net result."""

    revenue: Decimal
    expenses: Decimal
    profit: Decimal


class BalanceSheet(Schema):
    """Report cumulative positions and explicitly separated unclosed earnings."""

    assets: Decimal
    liabilities: Decimal
    contributed_equity: Decimal
    prior_earnings: Decimal
    current_profit: Decimal
    equity: Decimal
    difference: Decimal


class GeneralLedger(Schema):
    """Report an account's opening position, matching journals, and closing position."""

    account_id: UUID
    opening: Decimal
    entries: tuple[Entry, ...]
    closing: Decimal


class Export(Schema):
    """Represent complete ledger records in a versioned portable format."""

    format_version: int = 1
    ledger: LedgerConfig
    accounts: tuple[Account, ...]
    periods: tuple[Period, ...]
    entries: tuple[Entry, ...]
