from uuid import UUID
from datetime import datetime
from pydantic import Field, BaseModel, ConfigDict


class UnmatchCreate(BaseModel):
    """Require an explanation before removing a payment allocation."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Correction details
    reason: str = Field(min_length=1, max_length=500)


class UnmatchRead(BaseModel):
    """Retain the original document, allocation revision, reason, and attribution."""

    model_config = ConfigDict(from_attributes=True)

    # Removed allocation
    id: int
    bill_id: int | None
    invoice_id: int | None
    request_id: UUID
    transaction_id: int
    allocation_version: int

    # Correction details
    reason: str

    # Audit details
    created_at: datetime
    created_id: UUID
    updated_at: datetime
    updated_id: UUID
