import re
from typing import Annotated
from decimal import Decimal
from datetime import date
from pydantic import Field, TypeAdapter, BeforeValidator, StringConstraints

_MONTHS: tuple[str, ...] = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def _date(value: object) -> date:
    if type(value) is date:
        return value
    if isinstance(value, str):
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value)
        value = re.sub(r"^([A-Za-z]+) ([0-9]{1,2}), ", r"\2 \1 ", value)
        if match := re.fullmatch(r"([0-9]{1,2}) ([A-Za-z]+) ([0-9]{4})", value):
            day, month, year = match.groups()
            if month in _MONTHS:
                return date(int(year), _MONTHS.index(month) + 1, int(day))
    msg = "Expected a complete accounting date"
    raise ValueError(msg)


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
