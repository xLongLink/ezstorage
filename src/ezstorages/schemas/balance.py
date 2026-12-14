from pydantic import BaseModel, StrictInt
from ezstorages.types import AccountCode


class Balance(BaseModel, frozen=True, extra="forbid"):
    """Report gross movements and debit-minus-credit net in minor units."""

    account: AccountCode
    debit: StrictInt
    credit: StrictInt
    net: StrictInt
