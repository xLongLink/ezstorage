import re
import decimal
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
PORTABLE_TEXT = r"^[^\x00]*$"

type AccountCode = Annotated[
    str,
    StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=MAX_ACCOUNT_LENGTH, pattern=PORTABLE_TEXT),
]
type Money = Annotated[int, Field(strict=True, ge=-MAX_UNITS, le=MAX_UNITS)]
type AmountInput = int | float | Decimal

ACCOUNT_CODE = TypeAdapter(AccountCode)


def _minor_units(amount: AmountInput) -> int:
    """Convert major units to cents, rounding ties away from zero.

    Returns:
        Signed integer cents within the posting range.

    Raises:
        TypeError: The amount is not a number.
        ValueError: The amount is nonfinite or outside the storage range.

    """
    if isinstance(amount, bool) or not isinstance(amount, (int, float, Decimal)):
        msg = "Expected a numeric amount in major units"
        raise TypeError(msg)
    value = Decimal(str(amount)) if isinstance(amount, float) else Decimal(amount)
    if not value.is_finite():
        msg = "Amount must be finite"
        raise ValueError(msg)
    context = decimal.Context(prec=21, rounding=decimal.ROUND_HALF_UP)
    if value.copy_abs() >= context.add(major_units(MAX_UNITS), Decimal("0.005")):
        msg = "Amount exceeds the posting range"
        raise ValueError(msg)
    return int(value.quantize(Decimal("0.01"), context=context).scaleb(2, context=context))


def major_units(units: int) -> Decimal:
    """Convert integer minor units without rounding large totals.

    Returns:
        An exact amount with two decimal places.

    """
    return Decimal(f"{units}e-2")
