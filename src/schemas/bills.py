from typing import Literal
from decimal import Decimal
from datetime import UTC, date, datetime
from pydantic import (
    Field,
    BaseModel,
    ConfigDict,
    computed_field,
    field_validator,
    model_validator,
)


class BillCreate(BaseModel):
    """Validate a supplier bill before registration."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Bill details
    amount: Decimal = Field(gt=0, max_digits=11, decimal_places=2, allow_inf_nan=False)
    number: str = Field(min_length=1, max_length=100)
    due_on: date
    issued_on: date
    contact_id: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_dates(self) -> "BillCreate":
        """Reject due dates preceding the bill."""

        if self.due_on < self.issued_on:
            raise ValueError("Due date must be on or after the issue date")
        return self


class BillRead(BaseModel):
    """A bill with payment totals and immutable supplier details."""

    model_config = ConfigDict(from_attributes=True)

    # Bill details
    id: int
    number: str
    due_on: date
    paid_on: date | None = None
    supplier: str
    issued_on: date
    contact_id: int
    amount_cents: int

    # Contact snapshot
    email: str | None
    tax_id: str | None
    billing_address: str | None

    # Payment details
    paid_cents: int = 0

    @computed_field
    @property
    def outstanding_cents(self) -> int:
        """Return the unpaid portion, excluding voided payments."""

        return self.amount_cents - self.paid_cents

    @computed_field
    @property
    def status(self) -> Literal["unpaid", "partially_paid", "paid"]:
        """Describe settlement separately from whether the bill is overdue."""

        if self.outstanding_cents == 0:
            return "paid"
        return "partially_paid" if self.paid_cents else "unpaid"

    @computed_field
    @property
    def overdue(self) -> bool:
        """Identify outstanding bills past their due date in UTC."""

        return self.outstanding_cents > 0 and self.due_on < datetime.now(UTC).date()


class PaymentCreate(BaseModel):
    """Record a positive outgoing payment against a bill."""

    model_config = ConfigDict(extra="forbid")

    # Payment details
    amount: Decimal = Field(gt=0, max_digits=11, decimal_places=2, allow_inf_nan=False)
    paid_on: date
    account_id: int = Field(gt=0)
    category_id: int | None = Field(default=None, gt=0)

    @field_validator("category_id", mode="before")
    @classmethod
    def normalize_category(cls, value: object) -> object:
        """Treat the blank optional category selector as uncategorized."""

        return None if value == "" else value


class PaymentMatch(BaseModel):
    """Identify an existing outgoing payment to match to a bill."""

    model_config = ConfigDict(extra="forbid")

    # Payment details
    transaction_id: int = Field(gt=0)
