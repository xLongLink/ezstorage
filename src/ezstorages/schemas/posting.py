from typing import Self
from pydantic import BaseModel, model_validator
from ezstorages import money
from ezstorages.types import Amount, Currency, AccountCode


class Posting(BaseModel, frozen=True, extra="forbid", str_strip_whitespace=True):
    """Describe one debit-positive or credit-negative journal line."""

    account: AccountCode
    amount: Amount
    currency: Currency | None = None
    foreign_amount: Amount | None = None

    @model_validator(mode="after")
    def validate_currency(self) -> Self:
        """Tie the source amount to its currency and direction.

        Returns:
            The validated posting.

        Raises:
            ValueError: Source fields are incomplete, zero or inconsistent with the base amount.

        """
        if (self.currency is None) != (self.foreign_amount is None):
            msg = "Supply both currency and foreign_amount"
            raise ValueError(msg)
        if self.foreign_amount is not None:
            units = money.units(self.foreign_amount)
            if not units or (units < 0) != (self.amount < 0):
                msg = "Foreign amount must be nonzero and match the base amount sign"
                raise ValueError(msg)
        return self
