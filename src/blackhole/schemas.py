from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator, model_validator

from blackhole import money

Text = Annotated[str, Field(min_length=1, max_length=255)]
Amount = Annotated[Decimal, BeforeValidator(money.decimal)]


class Schema(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True, from_attributes=True)


class AccountType(StrEnum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


class Dimension(Schema):
    key: Text
    value: Text


class LedgerConfig(Schema):
    id: UUID = Field(default_factory=uuid4)
    name: Text
    scope: Text
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    scale: Annotated[int, Field(strict=True, ge=0, le=9)] = 2


class AccountConfig(Schema):
    id: UUID = Field(default_factory=uuid4)
    code: Text
    name: Text
    kind: AccountType
    parent_id: UUID | None = None
    postable: bool = True


class Account(AccountConfig):
    active: bool = True
    ledger_id: UUID


class PeriodConfig(Schema):
    id: UUID = Field(default_factory=uuid4)
    name: Text
    fiscal_year: Text
    start: date
    end: date

    @model_validator(mode="after")
    def dates(self) -> PeriodConfig:
        if self.start > self.end:
            raise ValueError("Period start must not exceed end")
        return self


class Period(PeriodConfig):
    ledger_id: UUID
    closed_at: datetime | None = None
    closed_by: str | None = None


class Posting(Schema):
    account_id: UUID
    amount: Amount
    dimensions: tuple[Dimension, ...] = ()
    reference: Text | None = None

    @field_validator("dimensions")
    @classmethod
    def unique_dimensions(cls, value: tuple[Dimension, ...]) -> tuple[Dimension, ...]:
        if len({item.key for item in value}) != len(value):
            raise ValueError("Dimension keys must be unique")
        return tuple(sorted(value, key=lambda item: item.key))


class Journal(Schema):
    date: date
    description: Annotated[str, Field(min_length=1, max_length=4000)]
    key: Text
    postings: Annotated[tuple[Posting, ...], Field(min_length=2, max_length=10000)]
    dimensions: tuple[Dimension, ...] = ()
    reference: Text | None = None
    corrects_id: UUID | None = None

    @field_validator("dimensions")
    @classmethod
    def unique_dimensions(cls, value: tuple[Dimension, ...]) -> tuple[Dimension, ...]:
        return Posting.unique_dimensions(value)


class Entry(Schema):
    id: UUID
    ledger_id: UUID
    date: date
    description: str
    key: str
    postings: tuple[Posting, ...]
    recorded_at: datetime
    actor: str
    reference: str | None = None
    corrects_id: UUID | None = None
    reverses_id: UUID | None = None


class ReportFilter(Schema):
    start: date | None = None
    end: date
    dimensions: tuple[Dimension, ...] = ()
    account_id: UUID | None = None
    descendants: bool = True

    @model_validator(mode="after")
    def dates(self) -> ReportFilter:
        if self.start is not None and self.start > self.end:
            raise ValueError("Report start must not exceed end")
        Posting.unique_dimensions(self.dimensions)
        return self


class Balance(Schema):
    account: Account
    debit: Decimal
    credit: Decimal
    net: Decimal
    normal: Decimal


class TrialBalance(Schema):
    rows: tuple[Balance, ...]
    debit: Decimal
    credit: Decimal
    difference: Decimal


class IncomeStatement(Schema):
    revenue: Decimal
    expenses: Decimal
    profit: Decimal


class BalanceSheet(Schema):
    assets: Decimal
    liabilities: Decimal
    contributed_equity: Decimal
    prior_earnings: Decimal
    current_profit: Decimal
    equity: Decimal
    difference: Decimal


class GeneralLedger(Schema):
    account_id: UUID
    opening: Decimal
    entries: tuple[Entry, ...]
    closing: Decimal


class Export(Schema):
    format_version: int = 1
    ledger: LedgerConfig
    accounts: tuple[Account, ...]
    periods: tuple[Period, ...]
    entries: tuple[Entry, ...]
