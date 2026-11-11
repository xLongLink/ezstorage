from typing import Literal
from datetime import date
from pydantic import Field, BaseModel, ConfigDict


class CashReportFilters(BaseModel):
    """Select an inclusive cash reporting period and an optional account."""

    model_config = ConfigDict(extra="forbid")

    # Report filters
    to_date: date | None = None
    from_date: date | None = None
    account_id: int | None = Field(default=None, gt=0)


class CashReportEntry(BaseModel):
    """Expose a non-voided external cash movement in the selected report."""

    # Cash movement
    id: int
    date: date
    account: str
    category: str
    direction: Literal["in", "out"]
    account_id: int
    category_id: int | None
    description: str
    amount_cents: int


class CashReportCategory(BaseModel):
    """Aggregate cash in and cash out for one classification."""

    # Cash totals
    category: str
    net_cents: int = 0
    category_id: int | None
    total_in_cents: int = 0
    total_out_cents: int = 0


class CashReport(BaseModel):
    """A categorized cash summary, not accrual profit or a balance sheet."""

    # Report filters
    account: str | None
    to_date: date | None
    from_date: date | None
    account_id: int | None

    # Cash totals
    entries: list[CashReportEntry]
    net_cents: int
    categories: list[CashReportCategory]
    total_in_cents: int
    total_out_cents: int
