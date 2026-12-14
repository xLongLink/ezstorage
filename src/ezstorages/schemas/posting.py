import math
import decimal
from typing import Self
from pydantic import BaseModel, field_validator
from ezstorages.types import Money, AccountCode, AmountInput


class Posting(BaseModel, frozen=True, extra="forbid", str_strip_whitespace=True):
    """Describe one debit-positive or credit-negative journal line in minor units."""

    account: AccountCode
    amount: Money

    @classmethod
    def from_amount(cls, account: str, amount: AmountInput) -> Self:
        """Convert floating-point major units to integer cents.

        Returns:
            A validated posting in minor units.

        Raises:
            ValueError: The amount is not finite.

        """
        if isinstance(amount, float):
            if not math.isfinite(amount):
                msg = "Amount must be finite"
                raise ValueError(msg)
            cents = decimal.Decimal(str(amount)).scaleb(2, context=decimal.Context(prec=20))
            amount = int(cents.to_integral_value(rounding=decimal.ROUND_HALF_UP))
        return cls(account=account, amount=amount)

    @field_validator("amount")
    @classmethod
    def _nonzero(cls, amount: int) -> int:
        if amount == 0:
            msg = "Posting amount must be nonzero"
            raise ValueError(msg)
        return amount
