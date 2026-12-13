from uuid import UUID
from typing import Unpack
from decimal import Decimal
from fractions import Fraction
from ezstorages import money, schemas
from dataclasses import dataclass
from ezstorages.exceptions import AccountingError

type DecimalInput = Decimal | str | int


def _rounded_units(value: Fraction) -> int:
    quotient, remainder = divmod(abs(value.numerator), value.denominator)
    rounded = quotient + (2 * remainder >= value.denominator)
    return -rounded if value < 0 else rounded


@dataclass(frozen=True)
class TaxAmounts:
    """Expose a cent-exact tax split whose net plus tax equals gross."""

    net: Decimal
    tax: Decimal
    gross: Decimal


def calculate_tax(amount: DecimalInput, rate: DecimalInput, *, inclusive: bool = False) -> TaxAmounts:
    """Split an amount using a fractional rate, such as 0.20.

    Returns:
        Net, tax rounded half-up, and gross. Inclusive amounts specify gross.

    Raises:
        AccountingError: The rate is negative or a monetary value is invalid.

    """
    units = money.units(amount)
    fraction = Fraction(money.decimal(rate))
    if fraction < 0:
        msg = "Tax rate must be nonnegative"
        raise AccountingError(msg)
    if inclusive:
        tax = _rounded_units(units * fraction / (1 + fraction))
        net, gross = units - tax, units
    else:
        tax = _rounded_units(units * fraction)
        net, gross = units, units + tax
    return TaxAmounts(gross=money.posting_amount(gross), net=money.amount(net), tax=money.amount(tax))


class _TaxSale(schemas.JournalHeader):
    amount: DecimalInput
    rate: DecimalInput


def taxable_journal(
    *,
    control_account_id: UUID,
    net_account_id: UUID,
    tax_account_id: UUID,
    inclusive: bool = False,
    **sale: Unpack[_TaxSale],
) -> schemas.Journal:
    """Debit gross to control and credit net and tax, reversing signs for refunds.

    Returns:
        A balanced journal without zero-value lines.

    Raises:
        AccountingError: Accounts overlap, gross is zero, or the tax split is invalid.
        TypeError: The sale lacks an amount or rate, or supplies its own postings.

    """
    accounts = (control_account_id, net_account_id, tax_account_id)
    if len(set(accounts)) != len(accounts):
        msg = "Tax journal requires three distinct accounts"
        raise AccountingError(msg)
    match sale:
        case {"amount": amount, "rate": rate, **header} if "postings" not in header:
            split = calculate_tax(amount, rate, inclusive=inclusive)
        case _:
            msg = "Supply amount and rate without explicit postings"
            raise TypeError(msg)
    if not split.gross:
        msg = "Tax journal requires a nonzero amount"
        raise AccountingError(msg)
    lines = ((control_account_id, split.gross), (net_account_id, split.net.copy_negate()), (tax_account_id, split.tax.copy_negate()))
    postings = tuple(schemas.Posting(account_id=account_id, amount=value) for account_id, value in lines if value)
    return schemas.Journal.model_validate({**header, "postings": postings})


def straight_line_depreciation(cost: DecimalInput, salvage: DecimalInput, periods: int) -> tuple[Decimal, ...]:
    """Allocate cost less salvage over equal periods.

    Returns:
        One charge per period, with the rounding remainder in the final period.

    Raises:
        AccountingError: Periods are not positive or salvage falls outside zero to cost.

    """
    cost_units, salvage_units = money.units(cost), money.units(salvage)
    if isinstance(periods, bool) or not isinstance(periods, int) or periods <= 0:
        msg = "Depreciation periods must be a positive integer"
        raise AccountingError(msg)
    if not 0 <= salvage_units <= cost_units:
        msg = "Depreciation requires 0 <= salvage <= cost"
        raise AccountingError(msg)
    remaining = cost_units - salvage_units
    regular = _rounded_units(Fraction(remaining, periods))
    schedule = []
    for period in range(periods):
        charge = remaining if period == periods - 1 else min(regular, remaining)
        schedule.append(money.amount(charge))
        remaining -= charge
    return tuple(schedule)


def convert_currency(amount: DecimalInput, rate: DecimalInput) -> Decimal:
    """Multiply by a positive target-per-source exchange rate.

    Returns:
        The target amount rounded half-up to cents.

    """
    return _convert(money.units(amount), rate)


def _convert(units: int, rate: DecimalInput) -> Decimal:
    fraction = Fraction(money.decimal(rate))
    if fraction <= 0:
        msg = "Exchange rate must be positive"
        raise AccountingError(msg)
    return money.posting_amount(_rounded_units(units * fraction))


def foreign_posting(*, account_id: UUID, foreign_amount: DecimalInput, currency: str, rate: DecimalInput) -> schemas.Posting:
    """Convert a foreign amount at the supplied rate.

    Returns:
        A posting retaining both the signed source and base amounts.

    Raises:
        AccountingError: Either amount is zero or the conversion is invalid.

    """
    units = money.units(foreign_amount)
    converted = _convert(units, rate)
    if not converted:
        msg = "Foreign posting requires nonzero foreign and base amounts"
        raise AccountingError(msg)
    return schemas.Posting(account_id=account_id, amount=converted, foreign_amount=money.amount(units), currency=currency)
