import datetime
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
    description: str = Field(min_length=1, max_length=255)


class TransactionRead(BaseModel):
    """Expose exact minor-unit amounts to the interface."""

    model_config = ConfigDict(from_attributes=True)

    # Cash movement
    id: int
    date: datetime.date
    direction: Literal["in", "out"]
    invoice_id: int | None
    description: str
    amount_cents: int


class Cashbook(BaseModel):
    """Cash movements and totals in a single bookkeeping currency."""

    # Cash totals
    entries: list[TransactionRead]
    net_cents: int
    total_in_cents: int
    total_out_cents: int
