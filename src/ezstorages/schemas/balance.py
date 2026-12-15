from decimal import Decimal
from pydantic import BaseModel
from ezstorages.types import AccountCode


class Balance(BaseModel, frozen=True, extra="forbid"):
    """Report gross movements and debit-minus-credit net in major units."""

    account: AccountCode
    debit: Decimal
    credit: Decimal
    net: Decimal
