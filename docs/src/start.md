# Quickstart

## Installation

Use Python 3.12 or later. Python includes the SQLite driver.

```sh
pip install ezstorages
```

## Simple Usage

Record a EUR 12 cash sale and deposit EUR 5 in the bank.

```python
from ezstorages import Ledger

ledger = Ledger("sqlite://")
cash = ledger["cash"]

cash.debit(credit="service-income", amount=1_200, description="Repair service")
cash.credit(debit="bank", amount=500, description="Bank deposit")
print(cash.balance())  # 700 cents
```
