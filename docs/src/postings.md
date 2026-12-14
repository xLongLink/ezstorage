# Journal entries

Continue with `ledger` and `cash` from [Ledger and accounts](./books). The shop has €80 in cash.

## Find the original payment

On 5 January, a customer leaves a refundable €50 tool deposit. Cash rises to €130. The shop owes the customer €50, so it credits a **liability**, an obligation to repay the money.

Use `record()` to add a description. The returned entry has a unique identifier (`id`) for looking up the payment before issuing a refund.

```python
deposits = ledger["deposits"]
deposit = ledger.record(
    deposits >> cash(5_000),
    date="2026-01-05",
    description="Refundable tool deposit",
)
entry = ledger.entry(deposit.id)
if entry is not None:
    print(entry.date, entry.description)
    # 2026-01-05 Refundable tool deposit
    for line in entry.postings:
        print(line.account, line.amount)
    # cash 5000
    # deposits -5000
```

`entry()` returns `None` for an unknown ID. Here the credit of 5,000 cents confirms the original €50 obligation.

## Split a refund

On 6 January a clerk records a €30 refund and a €20 tool hire fee. The two amounts account for the full €50 deposit. This is a **compound entry**: one transaction affects more than two accounts.

| Account | Reason | Signed cents |
| --- | --- | ---: |
| Deposits | Debit to reduce the liability by €50 | +5,000 |
| Cash | Credit to pay out €30 | −3,000 |
| Hire | Credit to record €20 of income | −2,000 |

Group the two credits with `+`. Their sum determines the debit to Deposits: 3,000 + 2,000 = 5,000 cents.

```python
hire = ledger["hire"]
refund = ledger.record(
    (cash(3_000) + hire(2_000)) >> deposits,
    date="2026-01-06",
    description="Refund less tool hire fee",
)
print(cash.balance())  # 100.00
print(ledger["deposits"].balance())  # 0.00
```

The ledger now shows €100 in the drawer and no remaining obligation to the customer.

You can also split the debit side or specify both totals. For example, if the customer had paid the €50 deposit in two parts, €30 in cash and €20 by bank transfer, the expression would be:

```python
split_deposit = deposits(5_000) >> (cash(3_000) + ledger["bank"](2_000))
```

Building an expression does not change balances. Use positive amounts and accounts from one ledger. Both totals must match, and an account cannot appear on both sides. `record()` lists debits first, then credits, in the order given within each group. Use `post()` for signed lines in a custom order.

## Correct a mistake

On 7 January the clerk checks the receipt. The shop actually returned all €50 and charged no fee. The entry balanced, but it overstated cash and income by €20 each.

A **reversal** adds an entry with the opposite amounts. It cancels the recorded fee, restores the €50 liability and brings the recorded cash back to €130.

```python
correction = "2026-01-07"
ledger.reverse(refund.id, date=correction, description="Cancel incorrect refund")
print(cash.balance())  # 130.00
print(ledger["deposits"].balance())  # -50.00
print(ledger["hire"].balance())  # 0.00
```

The journal retains both entries. Each entry permits one direct reversal, dated on or after the original.

## Record the full refund

Debit Deposits to clear the liability. Credit Cash to reduce the drawer balance to €130 − €50 = €80.

```python
ledger.record(
    cash >> deposits(5_000),
    date=correction,
    description="Full deposit refund",
)
print(cash.balance())  # 80.00
print(ledger["deposits"].balance())  # 0.00
```

The correction changes the records. The customer receives no second payment.

In [Balances and periods](./ledger), check the changes against the journal before closing January.
