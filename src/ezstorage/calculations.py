from uuid import UUID
from decimal import Decimal
from datetime import date
from ezstorage import money, schemas
from fractions import Fraction
from dataclasses import dataclass
from ezstorage.exceptions import AccountingError

type DecimalInput = Decimal | str | int


def _rounded_units(value: Fraction) -> int:
    quotient, remainder = divmod(abs(value.numerator), value.denominator)
    rounded = quotient + (2 * remainder >= value.denominator)
    return -rounded if value < 0 else rounded


def _amount(units: int) -> Decimal:
    value = money.amount(units)
    money.units(value)
    return value


@dataclass(frozen=True)
class TaxAmounts:
    """Expose a cent-exact tax split whose net plus tax equals gross."""

    net: Decimal
    tax: Decimal
    gross: Decimal


def calculate_tax(amount: DecimalInput, rate: DecimalInput, *, inclusive: bool = False) -> TaxAmounts:
    """Split an amount using a nonnegative fractional rate, such as 0.20."""
    units = money.units(amount)
    fraction = Fraction(money.decimal(rate))
    if fraction < 0:
        raise AccountingError("Tax rate must be nonnegative")
    if inclusive:
        tax = _rounded_units(units * fraction / (1 + fraction))
        net, gross = units - tax, units
    else:
        tax = _rounded_units(units * fraction)
        net, gross = units, units + tax
    return TaxAmounts(net=_amount(net), tax=_amount(tax), gross=_amount(gross))


def taxable_journal(
    *,
    date: date,
    key: str,
    description: str,
    amount: DecimalInput,
    rate: DecimalInput,
    control_account_id: UUID,
    net_account_id: UUID,
    tax_account_id: UUID,
    inclusive: bool = False,
) -> schemas.Journal:
    """Debit gross to control and credit net and tax, reversing signs for refunds."""
    if len({control_account_id, net_account_id, tax_account_id}) != 3:
        raise AccountingError("Tax journal requires three distinct accounts")
    split = calculate_tax(amount, rate, inclusive=inclusive)
    lines = (
        (control_account_id, money.units(split.gross)),
        (net_account_id, -money.units(split.net)),
        (tax_account_id, -money.units(split.tax)),
    )
    postings = tuple(schemas.Posting(account_id=account_id, amount=money.amount(units)) for account_id, units in lines if units)
    if len(postings) < 2:
        raise AccountingError("Tax journal requires a nonzero amount")
    return schemas.Journal(date=date, key=key, description=description, postings=postings)


def straight_line_depreciation(cost: DecimalInput, salvage: DecimalInput, periods: int) -> tuple[Decimal, ...]:
    """Allocate cost less salvage over equal periods, settling rounding in the last."""
    cost_units, salvage_units = money.units(cost), money.units(salvage)
    if isinstance(periods, bool) or not isinstance(periods, int) or periods <= 0:
        raise AccountingError("Depreciation periods must be a positive integer")
    if not 0 <= salvage_units <= cost_units:
        raise AccountingError("Depreciation requires 0 <= salvage <= cost")
    remaining = cost_units - salvage_units
    regular = _rounded_units(Fraction(remaining, periods))
    schedule = []
    for period in range(periods):
        charge = remaining if period == periods - 1 else min(regular, remaining)
        schedule.append(money.amount(charge))
        remaining -= charge
    return tuple(schedule)


def convert_currency(amount: DecimalInput, rate: DecimalInput) -> Decimal:
    """Multiply by a positive target-per-source rate and round half-up to cents."""
    units = money.units(amount)
    fraction = Fraction(money.decimal(rate))
    if fraction <= 0:
        raise AccountingError("Exchange rate must be positive")
    return _amount(_rounded_units(units * fraction))


def foreign_posting(*, account_id: UUID, foreign_amount: DecimalInput, currency: str, rate: DecimalInput) -> schemas.Posting:
    """Retain signed foreign units alongside their explicitly converted base amount."""
    original = money.amount(money.units(foreign_amount))
    converted = convert_currency(original, rate)
    if not original or not converted:
        raise AccountingError("Foreign posting requires nonzero foreign and base amounts")
    return schemas.Posting(account_id=account_id, amount=converted, foreign_amount=original, currency=currency)
