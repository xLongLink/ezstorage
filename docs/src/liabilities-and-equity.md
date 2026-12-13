# Liabilities and equity

Two shops hold the same cash. One borrowed it; the other received it from its owner. Who has a claim on the assets?

**Liabilities** are obligations to others. **Equity** is the owner’s interest left after deducting liabilities from assets.

<Concept src="/liabilities-and-equity.webp" alt="A signed bank agreement and a bundle of notes lie beside the owner as he takes money from his wallet for the shop’s cash box.">
  The bank loan increases <strong>liabilities</strong>. The owner’s capital contribution increases <strong>equity</strong>. Both increase the shop’s cash.
</Concept>

## 20 Current liabilities

These obligations fall due within a year or the normal operating cycle.

### 200 Trade creditors / Accounts payable

- **2000 Trade creditors / Accounts payable** — Amounts owed for goods or services received.
- **2030 Prepayments received** — A CHF 50 customer advance obliges the shop to deliver or refund.

Before the electricity bill arrives, the shop has CHF 1,000 of capital less CHF 120 rent. The **accounting equation** shows how the CHF 880 in Bank is financed.

<Equation :terms="[['Assets', '880'], ['Liabilities', '0'], ['Equity', '880']]" operators="=+" />

<!--@include: ../examples/shop.md-->

```python
from ezstorage import reports

sheet = reports.balance_sheet(accounting.trial_balance())
print(sheet.total_assets - sheet.total_liabilities)  # 880.00
print(sheet.total_equity)  # 880.00
```

The balance sheet includes the rent loss in equity even before closing.

<strong id="adjusting-entries">Accrual accounting</strong> records income when earned and expenses when incurred. An **adjusting entry** brings the accounts up to date at period-end.

<!--@include: ../examples/bill.md-->

With no income, January’s expenses equal its loss. Equity falls to CHF 860, but Bank still holds CHF 880.

<Equation :terms="[['Rent', '120'], ['Electricity', '20'], ['Expenses', '140']]" operators="+=" />

```python
from ezstorage import reports

balances = accounting.trial_balance()
print(reports.income_statement(balances).net_income)  # -140.00
print(accounting.balance(bank))  # 880.00
```

**February payment.** Debit Payable and credit Bank. This settles the bill without recording a second expense.

<Equation :terms="[['Bank', '880'], ['Bill paid', '20'], ['Bank', '860']]" operators="−=" />

::: details Python: Settle the January bill

```python
from datetime import date

accounting.transfer(
    debit=payable,
    credit=bank,
    amount="20.00",
    date=date(2026, 2, 5),
    key="payment:power:jan",
    description="Pay January electricity bill",
)
print(accounting.balance(payable))  # 0.00
print(accounting.balance(bank))  # 860.00
```
:::

### 210 Current interest-bearing liabilites {#current-borrowing}

An agreed overdraft lets the shop spend CHF 130 with only CHF 100 in Bank. It owes CHF 30 plus any interest.

- **2100 Bank borrowings and overdrafts** — Short-term bank debt.
- **2120 Liabilities from finance leasing transactions** — Principal due soon under a lease that finances an asset.
- **2140 Other current interest-bearing liabilities** — For example, a short-term private loan.

### 220 Other current liabilites {#other-current-liabilites}

On a CHF 108.10 sale including CHF 8.10 value added tax (VAT), the shop earns CHF 100 and owes the tax to the authority.

- **2200 VAT owed** — Track [VAT charged on sales](./sales#compound-journals).
- **2201 VAT according to VAT report** — Settlement amount after eligible deductions.
- **2206 Withholding tax owed** — Tax withheld on distributions.
- **2208 Direct taxes** — Taxes incurred but unpaid.
- **2209 Tax at source on wages and salaries owed / Withholding tax on …** — Payroll tax awaiting remittance.
- **2210 Other current liabilites (non-interest-bearing)** — Other short-term debts without interest.
- **2269 Dividends payable** — Declared dividends yet to be paid.
- **2270 Social security and pension funds owed** — Include [employee deductions and employer contributions](./staff-costs#post-a-payslip) awaiting remittance.

### 230 Deferred income and accrued expenses {#provisions}

If the electricity invoice is late, estimate January’s cost. Replace the estimate when billed, recording only the difference as an adjustment.

- **2300 Deferred income and accrued expenses** — Unbilled costs or income received for a future period.
- **2330 Short-term provisions** — Obligations of uncertain amount or timing, such as estimated warranty claims.

## 24 Non-current liabiliies {#24-non-current-liabilities}

Split debt by maturity. If CHF 50 of CHF 200 falls due next month and the rest in three years, CHF 150 is long term.

### 240 Long-term interest-bearing liabilities

- **2400 Bank borrowings and overdrafts** — Long-term bank debt.
- **2420 Liabilities from finance leasing transactions** — Principal due later than the amount in 2120.
- **2430 Debentures** — Debt securities issued to investors.
- **2450 Loans** — Other borrowing, such as a private loan.
- **2451 Mortgages** — Borrowing secured by property.

<strong id="borrow-chf-200">Borrowing.</strong> Now assume the entire CHF 200 loan is due in three years. No interest has accrued. Unlike [a sale](./sales), the advance increases cash and debt equally, leaving equity unchanged.

<Equation :terms="[['Bank', '1,060'], ['Loan', '200'], ['Equity', '860']]" operators="=+" />

::: details Python: Record the loan and check equity

```python
from datetime import date
from ezstorage import reports

loan = accounting.create_account(code="loan", kind="liability")
accounting.transfer(
    debit=bank,
    credit=loan,
    amount="200",
    date=date(2026, 2, 6),
    key="loan:draw",
    description="Receive a long-term loan",
)
sheet = reports.balance_sheet(accounting.trial_balance())
print(
    sheet.total_assets, sheet.total_liabilities, sheet.total_equity
)  # 1060.00 200.00 860.00
```
:::

### 250 Other long-term liabilities

- **2500 Other long-term liabilities (non-interest bearing)** — A refundable, interest-free tenant deposit due back in three years is debt, not rent.

### 260 Provisions and similiar items required by law

- **2600 Long-term provisions** — Estimated cost of a binding duty to restore altered premises in several years. Voluntary renovation plans alone create no obligation.

## 28 Shareholder's equity

Equity can also be checked from the owner’s contribution and the shop’s result. Assume no distributions or other changes.

### 280 Basic, shareholder or foundation capital

- **2800 Basic, shareholder or foundation capital** — Expenses reduce equity, not the original contribution.

<Equation :terms="[['Capital', '1,000'], ['Loss', '140'], ['Equity', '860']]" operators="−=" />

Negate the credit balance to display contributed capital as positive, then add the signed result.

```python
from ezstorage import reports

contributed = -accounting.balance(capital)
result = reports.income_statement(accounting.trial_balance()).net_income
print(contributed, result, contributed + result)  # 1000.00 -140.00 860.00
```

This matches CHF 1,060 in assets less CHF 200 owed.

### 290 Reserves and retained earnings, own capital shares and disposable profit {#retained-earnings}

A reserve is a component of equity, not a separate cash deposit.

- **2900 Statutory capital reserve** — Qualifying contributions above nominal share capital.
- **2950 Statutory retained earnings** — Earnings set aside by law.
- **2955 Revaluation reserve** — Permitted revaluation increases.
- **2960 Voluntary retained earnings** — Profits retained by choice.
- **2965 Own capital shares as negative items** — Deduct the company’s own shares from equity.
- **2970 Profit carried forward or loss carried forward as negative item** — Prior results, less accumulated losses.
- **2979 Annual profit or loss as negative items** — The [year’s result](./accounts#income-statement) increases equity for profit and reduces it for loss.
