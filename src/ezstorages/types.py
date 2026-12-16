import re
from typing import Annotated
from decimal import Decimal
from datetime import date
from pydantic import Field, TypeAdapter, BeforeValidator, StringConstraints

_MONTHS = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}


def _date(value: object) -> date:
    if type(value) is date:
        return value
    if isinstance(value, str):
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value)
        value = re.sub(r"^([A-Za-z]+) ([0-9]{1,2}), ", r"\2 \1 ", value)
        if match := re.fullmatch(r"([0-9]{1,2}) ([A-Za-z]+) ([0-9]{4})", value):
            day, month, year = match.groups()
            month_number = _MONTHS.get(month)
            if month_number is not None:
                return date(int(year), month_number, int(day))
    msg = "Expected a complete accounting date"
    raise ValueError(msg)


type DateInput = date | str
type AccountingDate = Annotated[date, BeforeValidator(_date)]

MAX_UNITS = 9_000_000_000_000_000_000
MAX_ACCOUNT_LENGTH = 255

type AccountCode = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=MAX_ACCOUNT_LENGTH)]
type Money = Annotated[int, Field(strict=True, ge=-MAX_UNITS, le=MAX_UNITS)]
type AmountInput = Money | float

ACCOUNT_CODE = TypeAdapter(AccountCode)


def major_units(units: int) -> Decimal:
    """Convert integer minor units without rounding large totals.

    Returns:
        An exact amount with two decimal places.

    """
    return Decimal(f"{units}e-2")
