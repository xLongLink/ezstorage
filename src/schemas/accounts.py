from decimal import Decimal
from pydantic import Field, BaseModel, ConfigDict


class AccountCreate(BaseModel):
    """Validate an account and its balance before recorded movements."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Account details
    name: str = Field(min_length=1, max_length=100)
    opening: Decimal = Field(
        default=Decimal("0.00"), max_digits=11, decimal_places=2, allow_inf_nan=False
    )


class AccountRead(BaseModel):
    """Expose an opening balance and a derived current balance in cents."""

    model_config = ConfigDict(from_attributes=True)

    # Account details
    id: int
    name: str
    balance_cents: int = 0
    opening_cents: int
