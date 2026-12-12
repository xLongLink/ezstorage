import io
import sys
import pytest
import subprocess
from uuid import uuid4
from decimal import Decimal, localcontext
from datetime import UTC, date, datetime
from ezstorage import console, schemas
from rich.console import Console
from collections.abc import Callable


def test_journal_labels_metadata_signs_and_totals() -> None:
    """Keep literal host text, posting directions, and totals in plain output."""
    cash_id, income_id = uuid4(), uuid4()
    entry = schemas.Entry(
        id=uuid4(),
        ledger_id=uuid4(),
        date=date(2026, 1, 2),
        description="[bold]Sale[/bold]",
        key="sale-1",
        actor="test",
        recorded_at=datetime(2026, 1, 2, tzinfo=UTC),
        postings=(
            schemas.Posting(account_id=cash_id, amount="1200.25", cost_center="Shop", currency="EUR", foreign_amount="1100.10"),
            schemas.Posting(account_id=income_id, amount="-1200.25"),
        ),
    )
    second = entry.model_copy(
        update={
            "id": uuid4(),
            "key": "sale-2",
            "postings": (
                schemas.Posting(account_id=cash_id, amount="0.75"),
                schemas.Posting(account_id=income_id, amount="-0.75", currency="CHF", foreign_amount="-0.50"),
            ),
        }
    )
    stream = io.StringIO()
    terminal = Console(file=stream, width=200, force_terminal=False)
    console.journal(iter([entry, second]), account_labels={cash_id: "[red]Cash[/red]"}, console=terminal)
    output = stream.getvalue()
    assert "[bold]Sale[/bold]" in output
    assert "[red]Cash[/red]" in output
    assert str(income_id) in output
    assert "Shop" in output
    assert "EUR" in output
    assert "1,100.10" in output
    assert "CHF" in output
    assert "-0.50" in output
    assert "2026-01-02" in output
    assert "sale-1" in output
    assert "-1,200.25" not in output
    assert next(line for line in output.splitlines() if "Total" in line).split() == ["Total", "1,201.00", "1,201.00"]
    assert "\x1b" not in output


def test_journal_omits_unused_metadata_columns() -> None:
    """Leave optional columns out when no posting carries that metadata."""
    entry = schemas.Entry(
        id=uuid4(),
        ledger_id=uuid4(),
        date=date(2026, 1, 2),
        description="Sale",
        key="sale-1",
        actor="test",
        recorded_at=datetime(2026, 1, 2, tzinfo=UTC),
        postings=(schemas.Posting(account_id=uuid4(), amount="2.50"), schemas.Posting(account_id=uuid4(), amount="-2.50")),
    )
    stream = io.StringIO()
    terminal = Console(file=stream, width=120, force_terminal=False)
    console.journal([entry], console=terminal)
    output = stream.getvalue()
    assert "Currency" not in output
    assert "Foreign amount" not in output
    assert "Cost center" not in output
    assert next(line for line in output.splitlines() if "Total" in line).split() == ["Total", "2.50", "2.50"]


def test_trial_balance_exact_totals_labels_and_signed_net() -> None:
    """Preserve large totals even under a low ambient Decimal precision."""
    ledger_id = uuid4()
    cash = schemas.Account(ledger_id=ledger_id, code="1000", name="Cash")
    income = schemas.Account(ledger_id=ledger_id, code="4000", name="Income")
    unnamed = schemas.Account(ledger_id=ledger_id, code="9999")
    balances = (
        schemas.Balance(account=cash, debit=Decimal("90000000000000000.01"), credit=Decimal("0"), net=Decimal("90000000000000000.01")),
        schemas.Balance(account=income, debit=Decimal("0"), credit=Decimal("90000000000000000.01"), net=Decimal("-90000000000000000.01")),
        schemas.Balance(account=unnamed, debit=Decimal("0"), credit=Decimal("0"), net=Decimal("0")),
    )
    stream = io.StringIO()
    terminal = Console(file=stream, width=160, force_terminal=False)
    with localcontext() as context:
        context.prec = 3
        console.trial_balance(
            iter(balances), account_labels={income.id: "[bold]Sales[/bold]"}, console=terminal, title="[bold]January[/bold]"
        )
    output = stream.getvalue()
    assert "[bold]January[/bold]" in output
    assert "Cash" in output
    assert "[bold]Sales[/bold]" in output
    assert "Income" not in output
    assert "-90,000,000,000,000,000.01" in output
    assert next(line for line in output.splitlines() if "9999" in line).split() == ["9999", "9999", "0.00", "0.00", "0.00"]
    assert next(line for line in output.splitlines() if "Total" in line).split() == [
        "Total",
        "90,000,000,000,000,000.01",
        "90,000,000,000,000,000.01",
        "0.00",
    ]
    assert "\x1b" not in output


@pytest.mark.parametrize("render", [console.journal, console.trial_balance])
def test_empty_reports_on_ascii_streams(render: Callable[..., None], capsys: pytest.CaptureFixture[str]) -> None:
    """Print an empty report with zero totals on a plain ASCII terminal."""
    buffer = io.BytesIO()
    stream = io.TextIOWrapper(buffer, encoding="ascii")
    terminal = Console(file=stream, width=80, force_terminal=False)
    render(iter(()), console=terminal)
    stream.flush()
    output = buffer.getvalue().decode("ascii")
    totals = next(line for line in output.splitlines() if "Total" in line)
    assert "0.00" in totals
    assert "\x1b" not in output
    render(iter(()))
    assert "Total" in capsys.readouterr().out


def test_fractional_minor_units_are_not_silently_rounded() -> None:
    """Reject a non-engine report that would lose precision in the table."""
    account = schemas.Account(ledger_id=uuid4(), code="1000")
    balance = schemas.Balance(account=account, debit=Decimal("0.001"), credit=Decimal("0"), net=Decimal("0.001"))
    stream = io.StringIO()
    terminal = Console(file=stream, force_terminal=False)
    with pytest.raises(ValueError, match="fractional minor units"):
        console.trial_balance([balance], console=terminal)
    assert stream.getvalue() == ""


def test_core_import_does_not_require_rich() -> None:
    """Keep the accounting engine usable when the console extra is absent."""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            """
import builtins
original_import = builtins.__import__
def without_rich(name, *args, **kwargs):
    if name == "rich" or name.startswith("rich."):
        raise ModuleNotFoundError("Rich is not installed")
    return original_import(name, *args, **kwargs)
builtins.__import__ = without_rich
from ezstorage import Accounting, schemas
""",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
