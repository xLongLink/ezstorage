from typing import Any
from decimal import Decimal, localcontext


def calculate(scenario: dict[str, Any], end: str) -> dict[str, Any]:
    """Small independent calculator: no production imports or ORM use."""
    with localcontext() as context:
        context.prec = 80
        balances = dict.fromkeys(scenario["accounts"], Decimal(0))
        debit_total = credit_total = Decimal(0)
        for transaction in scenario["transactions"]:
            if transaction["date"] > end:
                continue
            values = [Decimal(line[1]) for line in transaction["lines"]]
            if len(values) < 2 or sum(values) != 0 or any(value == 0 for value in values):
                raise ValueError("Invalid canonical transaction")
            for line, value in zip(transaction["lines"], values, strict=True):
                balances[line[0]] += value
                if value > 0:
                    debit_total += value
                else:
                    credit_total -= value
        totals = {kind: Decimal(0) for kind in ("asset", "liability", "equity", "revenue", "expense")}
        for account, balance in balances.items():
            totals[scenario["accounts"][account]] += balance
        profit = -totals["revenue"] - totals["expense"]
        return {
            "balances": balances,
            "debits": debit_total,
            "credits": credit_total,
            "revenue": -totals["revenue"],
            "expenses": totals["expense"],
            "profit": profit,
            "assets": totals["asset"],
            "liabilities": -totals["liability"],
            "equity": -totals["equity"] + profit,
        }
