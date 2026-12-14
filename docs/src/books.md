---
sketchTables: true
---

# Books and accounts

An **accounting entity** is a company, project or other unit that keeps its own records. Its **ledger** groups transactions by account. EZstorages stores one ledger per database.

```mermaid
flowchart TD
    accTitle: A repair shop’s ledger and accounts
    accDescr: The repair shop keeps one ledger with separate accounts for bank funds, refundable deposits and service fees.
    shop("Repair shop") --> ledger("Ledger")
    ledger --> bank("Bank<br/>Money held"):::output
    ledger --> deposits("Deposits<br/>Money owed"):::output
    ledger --> fees("Fees<br/>Income earned"):::output
```

## Choose account codes

An **account** tracks one category, such as money in the bank. The **chart of accounts** lists these categories and their identifying codes.

Your application defines the codes. Use the same code for every posting and report. For example, EZstorages treats `bank` and `Bank` as separate accounts.

```python
from ezstorages import Ledger

ledger = Ledger()
bank = ledger["bank"]
print(bank.balance())  # 0
```

## Major and minor units

Choose one **base currency** for the ledger. EZstorages stores integer amounts without a currency code. For euros, the **major unit** is the euro and the **minor unit** is the cent.

Multiply euro amounts by 100 to get cents. For example, a customer pays a deposit and a separate processing fee:

| Payment | Euros | Cents |
| --- | ---: | ---: |
| Deposit | 75.00 | 7,500 |
| Fee | 0.25 | 25 |
| === | === | === |
| **Total paid** | **75.25** | **7,525** |

```python
deposit = 75 * 100
fee = 25
print(deposit + fee)  # 7525
```

The [API](./api#journal-requirements) requires an integer, so it rejects `7525.0`.

### Foreign amounts

Convert receipts to the ledger’s base currency before posting. At EUR 1.085 per USD, USD 100 equals EUR 108.50. Post `10850` cents.

Use `Decimal` to calculate the amount before rounding to whole cents. This example rounds half a cent up.

```python
from decimal import Decimal, ROUND_HALF_UP

euros = Decimal("100") * Decimal("1.085")
cents = (euros * 100).to_integral_value(rounding=ROUND_HALF_UP)
print(int(cents))  # 10850
```

## Debits and credits

**Debit** and **credit** are the two sides of an entry. Their effect depends on the account type.

| Account type | Debit | Credit |
| --- | --- | --- |
| Assets | Increase | Decrease |
| Liabilities | Decrease | Increase |
| Equity | Decrease | Increase |
| Income | Decrease | Increase |
| Expenses | Increase | Decrease |

## Record a first entry

On 1 January 2026, a customer pays a refundable EUR 75 deposit without a fee. The money in the bank is an asset. The obligation to repay it is a liability, not income.

```mermaid
flowchart LR
    payment("EUR 75 deposit") --> bank("Bank · Asset<br/>Debit EUR 75"):::output
    payment --> deposits("Deposits · Liability<br/>Credit EUR 75"):::output
```

```python
from datetime import date

bank.debit(credit="deposits", amount=deposit, date=date(2026, 1, 1), description="Refundable deposit")
print(bank.balance())               # 7500
print(ledger["deposits"].balance())  # -7500
```

Both the asset and the liability increase by EUR 75. The negative sign indicates a credit balance.
