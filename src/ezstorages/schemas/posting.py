from typing import Self
from pydantic import BaseModel, field_validator
from ezstorages.types import Money, AccountCode, AmountInput, _minor_units


class Posting(BaseModel, frozen=True, extra="forbid"):
    """Describe one debit-positive or credit-negative journal line in minor units."""

    account: AccountCode
    amount: Money

    @classmethod
    def from_amount(cls, account: str, amount: AmountInput) -> Self:
        """Round a major-unit amount to integer cents.

        Returns:
            A validated posting in minor units.

        """
        return cls(account=account, amount=_minor_units(amount))

    @field_validator("amount")
    @classmethod
    def _nonzero(cls, amount: int) -> int:
        if amount == 0:
            msg = "Posting amount must be nonzero"
            raise ValueError(msg)
        return amount
