from typing import Annotated
from decimal import Decimal
from datetime import date
from dateutil import parser
from pydantic import Field, TypeAdapter, BeforeValidator, StringConstraints


def _date(value: object) -> object:
    return parser.parse(value).date() if isinstance(value, str) else value


type DateInput = date | str
type AccountingDate = Annotated[date, BeforeValidator(_date)]

MAX_UNITS = 9_000_000_000_000_000_000

type AccountCode = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=255)]
type Money = Annotated[int, Field(strict=True, ge=-MAX_UNITS, le=MAX_UNITS)]
type AmountInput = Money | float
ACCOUNT_CODE = TypeAdapter(AccountCode)


def major_units(units: int) -> Decimal:
    """Convert integer minor units without rounding large totals.

    Returns:
        An exact amount with two decimal places.

    """
    return Decimal(f"{units}e-2")
