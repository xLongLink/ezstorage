from decimal import Decimal
from datetime import date
from pydantic import Field, BaseModel, ConfigDict, model_validator


class InvoiceCreate(BaseModel):
    """Validate a customer invoice before registration."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Invoice details
    amount: Decimal = Field(gt=0, max_digits=11, decimal_places=2, allow_inf_nan=False)
    number: str = Field(min_length=1, max_length=100)
    due_on: date
    customer: str = Field(min_length=1, max_length=255)
    issued_on: date

    @model_validator(mode="after")
    def validate_dates(self) -> "InvoiceCreate":
        """Reject due dates preceding the invoice."""

        if self.due_on < self.issued_on:
            raise ValueError("Due date must be on or after the issue date")
        return self


class InvoiceRead(BaseModel):
    """An invoice with its payment date, if money has been received."""

    model_config = ConfigDict(from_attributes=True)

    # Invoice details
    id: int
    number: str
    due_on: date
    paid_on: date | None = None
    customer: str
    issued_on: date
    amount_cents: int


class PaymentCreate(BaseModel):
    """Record the date a customer paid the full invoice."""

    model_config = ConfigDict(extra="forbid")

    # Payment details
    paid_on: date
