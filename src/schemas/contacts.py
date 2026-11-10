from uuid import UUID
from typing import Literal
from datetime import datetime
from pydantic import Field, EmailStr, BaseModel, ConfigDict, field_validator


class ContactWrite(BaseModel):
    """Validate contact details for creation or full replacement."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Contact details
    name: str = Field(min_length=1, max_length=255)
    role: Literal["customer", "supplier", "both"]
    email: EmailStr | None = Field(default=None, max_length=254)
    tax_id: str | None = Field(default=None, max_length=100)
    billing_address: str | None = Field(default=None, max_length=2000)

    @field_validator("email", "tax_id", "billing_address", mode="before")
    @classmethod
    def normalize_optional_details(cls, value: object) -> object:
        """Store blank optional form fields as absent details."""

        if isinstance(value, str) and not value.strip():
            return None
        return value


class ContactRead(BaseModel):
    """Expose contact details, archive state, and attribution."""

    model_config = ConfigDict(from_attributes=True)

    # Contact details
    id: int
    name: str
    role: Literal["customer", "supplier", "both"]
    email: str | None
    tax_id: str | None
    billing_address: str | None

    # Archive details
    archived_at: datetime | None

    # Audit details
    created_at: datetime
    created_id: UUID
    updated_at: datetime
    updated_id: UUID
