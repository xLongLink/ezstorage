import datetime
from uuid import UUID
from decimal import Decimal
from pydantic import Field, BaseModel, ConfigDict, model_validator


class TransferCreate(BaseModel):
    """Validate a full transfer between distinct accounts."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Transfer details
    date: datetime.date
    amount: Decimal = Field(gt=0, max_digits=11, decimal_places=2, allow_inf_nan=False)
    source_id: int = Field(gt=0)
    description: str = Field(min_length=1, max_length=255)
    destination_id: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_accounts(self) -> "TransferCreate":
        """Reject transfers that cannot change either account balance."""

        if self.source_id == self.destination_id:
            raise ValueError("Source and destination accounts must differ")
        return self


class TransferRead(BaseModel):
    """A transfer with its original details and correction history."""

    model_config = ConfigDict(from_attributes=True)

    # Transfer details
    id: int
    date: datetime.date
    source_id: int
    description: str
    amount_cents: int
    destination_id: int

    # Void details
    voided_at: datetime.datetime | None
    void_reason: str | None

    # Audit details
    created_at: datetime.datetime
    created_id: UUID
    updated_at: datetime.datetime
    updated_id: UUID


class TransferVoid(BaseModel):
    """Require an explanation before voiding both effects of a transfer."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Void details
    reason: str = Field(min_length=1, max_length=500)
