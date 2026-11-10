import datetime
from uuid import UUID
from typing import Literal
from decimal import Decimal
from pydantic import Field, BaseModel, ConfigDict


class TransactionCreate(BaseModel):
    """Validate manually recorded cash movements."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Cash movement
    date: datetime.date
    amount: Decimal = Field(gt=0, max_digits=11, decimal_places=2, allow_inf_nan=False)
    direction: Literal["in", "out"]
    account_id: int = Field(gt=0)
    description: str = Field(min_length=1, max_length=255)


class TransactionRead(BaseModel):
    """Expose exact minor-unit amounts to the interface."""

    model_config = ConfigDict(from_attributes=True)

    # Cash movement
    id: int
    date: datetime.date
    direction: Literal["in", "out"]
    account_id: int
    invoice_id: int | None
    request_id: UUID | None
    description: str
    amount_cents: int

    # Void details
    voided_at: datetime.datetime | None
    void_reason: str | None

    # Audit details
    created_at: datetime.datetime
    created_id: UUID
    updated_at: datetime.datetime
    updated_id: UUID


class TransactionVoid(BaseModel):
    """Require an explanation before voiding an incorrect cash movement."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Void details
    reason: str = Field(min_length=1, max_length=500)


class Cashbook(BaseModel):
    """Cash movements and totals in a single bookkeeping currency."""

    # Cash totals
    entries: list[TransactionRead]
    net_cents: int
    total_in_cents: int
    total_out_cents: int
