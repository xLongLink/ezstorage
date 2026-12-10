import io
import os
import re
import csv
import shutil
import subprocess
from typing import Any
from decimal import Decimal
from pathlib import Path
from beancount import loader
from beancount.core import data, realization
from importlib.metadata import version

ROOTS = {"asset": "Assets", "liability": "Liabilities", "equity": "Equity", "revenue": "Income", "expense": "Expenses"}


def name(account: str, scenario: dict[str, Any]) -> str:
    """Translate canonical names into the reference engines' account classifications."""
    return f"{ROOTS[scenario['accounts'][account]]}:{account}"


def beancount(scenario: dict[str, Any], end: str, path: Path) -> dict[str, Any]:
    """Execute pinned Beancount against independently translated canonical inputs."""
    if version("beancount") != "3.2.0":
        raise RuntimeError("Differential tests require beancount==3.2.0")
    text = ['option "operating_currency" "USD"']
    text.extend(f"2026-01-01 open {name(account, scenario)} USD" for account in scenario["accounts"])
    for transaction in scenario["transactions"]:
        if transaction["date"] <= end:
            text.append(f'{transaction["date"]} * "{transaction["description"]}"')
            text.extend(f"  {name(line[0], scenario)}  {line[1]} USD" for line in transaction["lines"])
    path.write_text("\n".join(text) + "\n")
    entries, errors, _ = loader.load_file(str(path))
    if errors:
        raise AssertionError(errors)
    root = realization.realize(entries)
    balances = {}
    for account in scenario["accounts"]:
        realized = realization.get(root, name(account, scenario))
        balances[account] = realized.balance.get_currency_units("USD").number if realized is not None else Decimal(0)
    debit_total = credit_total = Decimal(0)
    for entry in entries:
        if isinstance(entry, data.Transaction):
            for posting in entry.postings:
                if posting.units.number > 0:
                    debit_total += posting.units.number
                else:
                    credit_total -= posting.units.number
    return {"balances": balances, "debits": debit_total, "credits": credit_total}


def hledger(scenario: dict[str, Any], end: str, path: Path) -> dict[str, Any]:
    """Execute pinned hledger and retain its inputs and normalized balance output."""
    binary = os.environ.get("HLEDGER") or shutil.which("hledger")
    if binary is None:
        raise RuntimeError("Mandatory reference engine hledger 1.42.1 is missing; set HLEDGER")
    release = subprocess.run([binary, "--version"], check=True, capture_output=True, text=True).stdout
    if not re.match(r"hledger 1\.42\.1(?:,|\s)", release):
        raise RuntimeError(f"Expected hledger 1.42.1, got {release}")
    text = ["commodity USD", "  format 1,000.00 USD"]
    text.extend(f"account {name(account, scenario)}" for account in scenario["accounts"])
    for transaction in scenario["transactions"]:
        if transaction["date"] <= end:
            text.append(f"\n{transaction['date']} {transaction['description']}")
            text.extend(f"  {name(line[0], scenario)}  {line[1]} USD" for line in transaction["lines"])
    path.write_text("\n".join(text) + "\n")
    result = subprocess.run(
        [binary, "-f", str(path), "balance", "--flat", "--no-total", "--output-format=csv"], check=True, capture_output=True, text=True
    )
    path.with_suffix(".csv").write_text(result.stdout)
    rows = csv.DictReader(io.StringIO(result.stdout))
    by_name = {row["account"]: Decimal(row["balance"].replace("USD", "").replace(",", "").strip()) for row in rows}
    balances = {account: by_name.get(name(account, scenario), Decimal(0)) for account in scenario["accounts"]}
    return {"balances": balances}


def statement_totals(balances: dict[str, Decimal], scenario: dict[str, Any]) -> dict[str, Decimal]:
    """Normalize signed external balances, not Blackhole output."""
    totals = dict.fromkeys(ROOTS, Decimal(0))
    for account, value in balances.items():
        totals[scenario["accounts"][account]] += value
    profit = -totals["revenue"] - totals["expense"]
    return {
        "assets": totals["asset"],
        "liabilities": -totals["liability"],
        "equity": -totals["equity"] + profit,
        "revenue": -totals["revenue"],
        "expenses": totals["expense"],
        "profit": profit,
    }
