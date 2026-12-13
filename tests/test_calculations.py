import pytest
from uuid import uuid4
from decimal import Decimal, localcontext
from datetime import date
from ezstorages import money, calculations
from ezstorages.exceptions import AccountingError


@pytest.mark.parametrize(
    ("amount", "inclusive", "expected"),
    [
        ("100.00", False, ("100.00", "20.00", "120.00")),
        ("120.00", True, ("100.00", "20.00", "120.00")),
        ("0.03", True, ("0.02", "0.01", "0.03")),
        ("-0.03", True, ("-0.02", "-0.01", "-0.03")),
    ],
)
def test_tax_split_preserves_gross(*, amount: str, inclusive: bool, expected: tuple[str, str, str]) -> None:
    """Keep inclusive totals exact and round signed half-cent tax away from zero."""
    result = calculations.calculate_tax(amount, "0.20", inclusive=inclusive)
    assert (result.net, result.tax, result.gross) == tuple(map(Decimal, expected))
    assert money.units(result.net) + money.units(result.tax) == money.units(result.gross)


@pytest.mark.parametrize(("amount", "rate", "expected"), [("100", "0.20", [12000, -10000, -2000]), ("-100", "0", [-10000, 10000])])
def test_tax_journal_balances_sales_refunds_and_zero_tax(amount: str, rate: str, expected: list[int]) -> None:
    """Post net and tax separately without zero lines, including refund direction."""
    control, revenue, tax = uuid4(), uuid4(), uuid4()
    journal = calculations.taxable_journal(
        date=date(2026, 1, 1),
        key="invoice:1",
        description="Sale",
        amount=amount,
        rate=rate,
        control_account_id=control,
        net_account_id=revenue,
        tax_account_id=tax,
    )
    assert [money.units(line.amount) for line in journal.postings] == expected
    assert sum(money.units(line.amount) for line in journal.postings) == 0
    assert [line.account_id for line in journal.postings] == ([control, revenue, tax] if rate != "0" else [control, revenue])


@pytest.mark.parametrize(
    ("cost", "salvage", "periods", "expected"),
    [("110", "10", 3, ["33.33", "33.33", "33.34"]), ("0.02", "0", 4, ["0.01", "0.01", "0.00", "0.00"]), ("10", "10", 2, ["0.00", "0.00"])],
)
def test_depreciation_reaches_salvage_without_negative_charges(cost: str, salvage: str, periods: int, expected: list[str]) -> None:
    """Settle the final cent and stop at salvage when early rounding exhausts cost."""
    schedule = calculations.straight_line_depreciation(cost, salvage, periods)
    assert schedule == tuple(map(Decimal, expected))
    assert sum(money.units(charge) for charge in schedule) == money.units(cost) - money.units(salvage)


@pytest.mark.parametrize(("amount", "rate", "expected"), [("1", "1.005", "1.01"), ("-1", "1.005", "-1.01"), ("100", "0.923456", "92.35")])
def test_currency_conversion_uses_explicit_direction_and_half_up(amount: str, rate: str, expected: str) -> None:
    """Multiply target-per-source rates and preserve the sign at rounding ties."""
    assert calculations.convert_currency(amount, rate) == Decimal(expected)


def test_calculations_ignore_decimal_context() -> None:
    """Prevent host precision from rounding tax, schedules, or exchange rates early."""
    with localcontext() as context:
        context.prec = 2
        split = calculations.calculate_tax("123456.78", "0.075")
        assert (split.tax, split.gross) == (Decimal("9259.26"), Decimal("132716.04"))
        assert calculations.convert_currency("123456.78", "1.23456789") == Decimal("152415.78")
        assert calculations.straight_line_depreciation("110", "10", 3)[-1] == Decimal("33.34")


def test_foreign_posting_keeps_original_and_base_signed_amounts() -> None:
    """Build a credit whose persisted foreign quantity is not its converted value."""
    posting = calculations.foreign_posting(account_id=uuid4(), foreign_amount="-100", currency="EUR", rate="1.085")
    assert posting.amount == Decimal("-108.50")
    assert posting.foreign_amount == Decimal("-100.00")
    assert posting.currency == "EUR"


@pytest.mark.parametrize("rate", [0, "-1", "NaN", True, 1.2])
def test_currency_conversion_rejects_invalid_rates(rate: object) -> None:
    """Reject absent-value, negative, nonfinite, and inexact exchange-rate inputs."""
    with pytest.raises(AccountingError):
        calculations.convert_currency("100", rate)


@pytest.mark.parametrize(
    ("cost", "salvage", "periods"),
    [("10", "11", 2), ("-1", "0", 2), ("10", "-1", 2), ("10", "0", 0), ("10", "0", True)],
)
def test_depreciation_rejects_invalid_asset_parameters(cost: str, salvage: str, periods: int) -> None:
    """Reject schedules that would increase an asset or have no valid useful life."""
    with pytest.raises(AccountingError):
        calculations.straight_line_depreciation(cost, salvage, periods)


def test_calculations_reject_fractional_cents_and_overflow() -> None:
    """Do not silently round input money or allow generated amounts beyond ledger limits."""
    with pytest.raises(AccountingError):
        calculations.calculate_tax("1.001", "0.2")
    with pytest.raises(AccountingError):
        calculations.calculate_tax("1", "-0.2")
    with pytest.raises(AccountingError):
        calculations.convert_currency("90000000000000000", "2")
    with pytest.raises(AccountingError):
        calculations.calculate_tax("90000000000000000", "0.2")


@pytest.mark.parametrize(("amount", "rate"), [("0", "1"), ("0.01", "0.01")])
def test_foreign_posting_rejects_zero_base_or_foreign_amount(amount: str, rate: str) -> None:
    """Do not produce foreign journal lines that the ledger cannot post."""
    with pytest.raises(AccountingError):
        calculations.foreign_posting(account_id=uuid4(), foreign_amount=amount, currency="EUR", rate=rate)


@pytest.mark.parametrize("duplicate_accounts", [False, True])
def test_tax_journal_rejects_zero_amount_or_overlapping_accounts(*, duplicate_accounts: bool) -> None:
    """Reject empty journals and ambiguous control, net, and tax account roles."""
    control, net, tax = uuid4(), uuid4(), uuid4()
    with pytest.raises(AccountingError):
        calculations.taxable_journal(
            date=date(2026, 1, 1),
            key="invoice:invalid",
            description="Invalid sale",
            amount="10" if duplicate_accounts else "0",
            rate="0.2",
            control_account_id=control,
            net_account_id=control if duplicate_accounts else net,
            tax_account_id=tax,
        )
