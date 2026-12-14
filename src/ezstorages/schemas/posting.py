from pydantic import BaseModel
from ezstorages.types import Money, AccountCode


class Posting(BaseModel, frozen=True, extra="forbid", str_strip_whitespace=True):
    """Describe one debit-positive or credit-negative journal line in minor units."""

    account: AccountCode
    amount: Money
