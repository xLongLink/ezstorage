from pydantic import BaseModel, StrictInt, computed_field
from ezstorages.types import AccountCode


class Balance(BaseModel, frozen=True, extra="forbid"):
    """Report gross movements and debit-minus-credit net in minor units."""

    account: AccountCode
    debit: StrictInt
    credit: StrictInt

    @computed_field
    @property
    def net(self) -> int:
        """Debits minus credits in minor units."""
        return self.debit - self.credit
