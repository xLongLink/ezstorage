# Liabilities and equity

## Current liabilities

### Trade creditors / Accounts payable

- [Trade creditors / Accounts payable](#adjusting-entries)
- Prepayments received

### Current interest-bearing liabilites

- Bank borrowings and overdrafts
- Liabilities from finance leasing transactions
- Other current interest-bearing liabilities

### Other current liabilites

- [VAT owed](./sales#vat-and-sales-tax)
- VAT according to VAT report
- Withholding tax owed
- Direct taxes
- Tax at source on wages and salaries owed / Withholding tax on …
- Other current liabilites (non-interest-bearing)
- Dividends payable
- Social security and pension funds owed

### Deferred income and accrued expenses

- Deferred income and accrued expenses
- Short-term provisions

### Adjusting entries

An adjusting entry puts income or expenses in the period they belong to. Cash can move later.

The [example ledger](#open-a-temporary-ledger) starts with a CHF 1,000 deposit and CHF 120 rent.

<!--@include: ../examples/bill.md-->

### Check January’s result

The business paid CHF 120 rent from its CHF 1,000 deposit. The unpaid bill brings expenses to CHF 140 without taking more cash from the bank.

<Flow :steps="[['Rent', '120', 'building'], ['Electricity', '20', 'power'], ['Expenses', '140', 'book']]" operators="+=" />

```python
from ezstorages import reports

balances = await accounting.trial_balance()
print(reports.income_statement(balances).net_income)  # -140.00
print(await accounting.balance(bank))  # 880.00
```

### Pay the bill in February

Clear the debt. Charging electricity again would count the expense twice.

<Flow :steps="[['Bank', '880', 'bank'], ['Payment', '20', 'power'], ['Bank', '860', 'bank']]" operators="−=" />

```python
await accounting.transfer(
    debit=payable,
    credit=bank,
    amount="20.00",
    date=date(2026, 2, 5),
    key="payment:power:jan",
    description="Pay January electricity bill",
)
print(await accounting.balance(payable))  # 0.00
print(await accounting.balance(bank))  # 860.00
```

## Non-current liabilities

### Long-term interest-bearing liabilities

- Bank borrowings and overdrafts
- Liabilities from finance leasing transactions
- Debentures
- [Loans](#borrow-chf-200)
- Mortgages

### Other long-term liabilities

- Other long-term liabilities (non-interest bearing)

### Provisions and similiar items required by law

- Long-term provisions

### Borrow CHF 200

After the [owner’s deposit and rent payment](#the-accounting-equation), the business has CHF 880 in the bank and no debt. It takes out a long-term loan.

The loan adds cash and debt equally. The owner’s share stays the same.

<Flow :steps="[['Bank', '1,080', 'bank'], ['Loan', '200', 'bill'], ['Equity', '880', 'wallet']]" operators="=+" />

```python
bank = 880
debt = 0
bank += 200
debt += 200
print(bank - debt)  # 880
```

## Shareholder's equity

### Basic, shareholder or foundation capital

- [Basic, shareholder or foundation capital](#the-accounting-equation)

### Reserves and retained earnings, own capital shares and disposable profit

- Statutory capital reserve
- Statutory retained earnings
- Revaluation reserve
- Voluntary retained earnings
- Own capital shares as negative items
- Profit carried forward or loss carried forward as negative item
- [Annual profit or loss as negative items](./accounts#income-statement)

### The accounting equation

**Assets = liabilities + equity.** What the business owns equals what it owes plus the owners’ share.

After paying CHF 120 rent from a CHF 1,000 deposit, the business has CHF 880 and no debts. All CHF 880 belongs to the owner.

<Flow :steps="[['Assets · Bank', '880', 'bank'], ['Liabilities · Debt', '0', 'bill'], ['Equity', '880', 'wallet']]" operators="=+" />

```python
bank = 1000 - 120
debt = 0
equity = bank - debt
print(equity)  # 880
```

A [long-term loan](#borrow-chf-200) increases both assets and liabilities without changing equity.

<!--@include: ../examples/start.md-->

<!--@include: ../examples/opening.md-->

<!--@include: ../examples/rent.md-->

<!--@include: ../examples/end.md-->
