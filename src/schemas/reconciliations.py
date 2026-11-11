import datetime
from uuid import UUID
from typing import Annotated
from decimal import Decimal
from pydantic import Field, BaseModel, ConfigDict, field_validator


class ReconciliationCreate(BaseModel):
    """Validate a statement closing balance and its selected cash movements."""

    model_config = ConfigDict(extra="forbid")

    # Statement details
    date: datetime.date
    closing: Decimal = Field(max_digits=11, decimal_places=2, allow_inf_nan=False)
    account_id: int = Field(gt=0)

    # Cleared movements
    transfer_ids: list[Annotated[int, Field(gt=0)]] = Field(
        default_factory=list, max_length=10000
    )
    transaction_ids: list[Annotated[int, Field(gt=0)]] = Field(
        default_factory=list, max_length=10000
    )

    @field_validator("transfer_ids", "transaction_ids")
    @classmethod
    def validate_movements(cls, values: list[int]) -> list[int]:
        """Reject duplicate selections and normalize their order for retries."""

        if len(values) != len(set(values)):
            raise ValueError("Each movement can be selected only once")
        return sorted(values)


class ReconciliationRead(BaseModel):
    """Expose completed statement checks and their original selections."""

    model_config = ConfigDict(from_attributes=True)

    # Statement details
    id: int
    date: datetime.date
    account_id: int
    request_id: UUID
    closing_cents: int
    opening_cents: int

    # Cleared movements
    transfer_ids: list[int] = Field(default_factory=list)
    transaction_ids: list[int] = Field(default_factory=list)

    # Correction details
    voided_at: datetime.datetime | None
    void_reason: str | None

    # Audit details
    created_at: datetime.datetime
    created_id: UUID
    updated_at: datetime.datetime
    updated_id: UUID


class ReconciliationVoid(BaseModel):
    """Require a reason before reopening the latest account statement."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Correction details
    reason: str = Field(min_length=1, max_length=500)
