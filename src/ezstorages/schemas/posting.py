from pydantic import BaseModel, field_validator
from ezstorages.types import Money, AccountCode


class Posting(BaseModel, frozen=True, extra="forbid", str_strip_whitespace=True):
    """Describe one debit-positive or credit-negative journal line in minor units."""

    account: AccountCode
    amount: Money

    @field_validator("amount")
    @classmethod
    def _nonzero(cls, amount: int) -> int:
        if amount == 0:
            msg = "Posting amount must be nonzero"
            raise ValueError(msg)
        return amount
