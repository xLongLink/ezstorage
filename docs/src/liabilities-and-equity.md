# Liabilities and equity

Two shops can have the same bank balance even if one borrowed the money and the other received it from its owner. To understand their financial positions, we need to distinguish the claims of lenders and suppliers from the owner’s interest.

**Liabilities** are obligations the shop must settle, such as loans and unpaid bills. **Equity** is the owner’s remaining interest in the shop’s assets after deducting all liabilities.

<Concept src="/liabilities-and-equity.webp" alt="A signed bank agreement and a bundle of notes lie beside the owner as he takes money from his wallet for the shop’s cash box.">
  The bank loan increases <strong>liabilities</strong>. The owner’s capital contribution increases <strong>equity</strong>. Both increase the shop’s cash.
</Concept>

## Accounts in this class

### 20 Current liabilities

Start with obligations due within a year or the normal operating cycle. The source of the obligation determines whether the shop owes a supplier, a lender or another party.

#### 200 Trade creditors / Accounts payable

Suppose the electricity supplier has sent its January bill. To see what changes when the shop records it, first establish the balances before the bill.

- **2000 Trade creditors / Accounts payable** — Record amounts due to suppliers for goods and services already received.
- **2030 Prepayments received** — A customer who pays CHF 50 before delivery gives the shop cash, but the shop still owes the customer goods or a refund.

##### The accounting equation

If we subtract liabilities from assets, the remainder is equity. Rearranging this relationship gives the **accounting equation**:

**Assets = liabilities + equity**

After the owner’s CHF 1,000 contribution and the CHF 120 rent payment, the shop’s only asset is CHF 880 in Bank. With no outstanding obligations, equity is CHF 880 − CHF 0 = CHF 880.

<Flow :steps="[['Assets · Bank', '880', 'bank'], ['Liabilities · Debt', '0', 'bill'], ['Equity', '880', 'wallet']]" operators="=+" />

<!--@include: ../examples/shop.md-->

```python
from ezstorage import reports

sheet = reports.balance_sheet(await accounting.trial_balance())
print(sheet.total_assets - sheet.total_liabilities)  # 880.00
print(sheet.total_equity)  # 880.00
```

The owner contributed CHF 1,000. The balance sheet includes the CHF 120 loss in equity, even before closing the period.

##### Adjusting entries

What happens if the shop uses electricity in January but pays in February? Under **accrual accounting**, the shop records expenses when it incurs them and income when it earns it. The payment date can differ from the date the business receives or provides a service.

An **adjusting entry** brings the accounts up to date at the end of a period. Without an entry for electricity already used, January’s expenses and liabilities would both be too low.

<!--@include: ../examples/bill.md-->

##### Check January’s result

The business paid CHF 120 rent from its CHF 1,000 deposit. The unpaid bill brings expenses to CHF 140 without taking more cash from the bank. With no sales, the shop reports a CHF 140 loss. Equity falls to CHF 860, which also equals CHF 880 in Bank less the CHF 20 payable.

<Flow :steps="[['Rent', '120', 'building'], ['Electricity', '20', 'power'], ['Expenses', '140', 'book']]" operators="+=" />

```python
balances = await accounting.trial_balance()
print(reports.income_statement(balances).net_income)  # -140.00
print(await accounting.balance(bank))  # 880.00
```

##### Pay the bill in February

The February payment settles the obligation recorded in January. Debit Payable to reduce the liability and credit Bank to reduce cash. Recording another expense would count the same electricity twice.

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

#### 210 Current interest-bearing liabilites {#current-borrowing}

An overdraft lets the shop spend more than its bank balance. If it has CHF 100 and draws CHF 130 under that agreement, it owes the bank CHF 30. The debt is distinct from the interest charged for using it.

- **2100 Bank borrowings and overdrafts** — Include short-term bank debt and overdrafts.
- **2120 Liabilities from finance leasing transactions** — Show the principal due soon on a finance lease, an arrangement that finances the use of an asset.
- **2140 Other current interest-bearing liabilities** — Include other short-term interest-bearing debt, such as a loan from a private lender.

#### 220 Other current liabilites {#other-current-liabilites}

Sometimes the shop collects or withholds money for someone else. On a CHF 108.10 sale that includes CHF 8.10 of VAT, only CHF 100 is revenue. The tax is a liability until it is settled or offset.

- **2200 VAT owed** — Track [VAT charged on sales](./sales#compound-journals).
- **2201 VAT according to VAT report** — Show the settlement amount determined in the VAT return after eligible deductions.
- **2206 Withholding tax owed** — Track withholding tax due on relevant distributions.
- **2208 Direct taxes** — Record direct taxes assessed or accrued but not yet paid.
- **2209 Tax at source on wages and salaries owed / Withholding tax on …** — Track tax deducted from employees’ wages for payment to the authorities.
- **2210 Other current liabilites (non-interest-bearing)** — Record other short-term debts that bear no interest.
- **2269 Dividends payable** — A declared dividend awaiting payment is a debt to shareholders.
- **2270 Social security and pension funds owed** — Include [employee deductions and employer contributions](./staff-costs#post-a-payslip) awaiting remittance.

#### 230 Deferred income and accrued expenses {#provisions}

If the January electricity bill has not arrived, the shop may still have enough information to estimate usage. Recognize the January cost once. When the invoice arrives, replace the estimate with the invoiced amount and account for any difference.

- **2300 Deferred income and accrued expenses** — Include expenses incurred but not yet billed, or income received for a later period, such as next month’s rent.
- **2330 Short-term provisions** — Record short-term provisions: obligations for which the settlement amount or date is uncertain, such as estimated warranty claims.

### 24 Non-current liabilities

Separate the part of a debt due later from the part due soon. For example, if CHF 50 of a CHF 200 loan falls due next month and the rest in three years, only CHF 150 is long term.

#### 240 Long-term interest-bearing liabilities

The following example assumes the full principal is due in three years and no interest has yet accrued.

- **2400 Bank borrowings and overdrafts** — Record the long-term portion of bank borrowing.
- **2420 Liabilities from finance leasing transactions** — Separate later finance lease instalments from the current principal in 2120.
- **2430 Debentures** — Debentures are debt securities issued to raise funds from investors.
- **2450 Loans** — Track other loans, including the private loan below.
- **2451 Mortgages** — Identify borrowing secured by real estate.

##### Borrow CHF 200

After paying the bill, the shop has CHF 860 in cash and no outstanding debt. A lender advances CHF 200. Cash rises to CHF 1,060, but the shop must repay CHF 200. Equity therefore remains CHF 860. Unlike [a sale](./sales), borrowing creates no income.

<Flow :steps="[['Bank', '1,060', 'bank'], ['Loan', '200', 'bill'], ['Equity', '860', 'wallet']]" operators="=+" />

```python
loan = await accounting.create_account(code="loan", kind="liability")
await accounting.transfer(
    debit=bank,
    credit=loan,
    amount="200",
    date=date(2026, 2, 6),
    key="loan:draw",
    description="Receive a long-term loan",
)
sheet = reports.balance_sheet(await accounting.trial_balance())
print(
    sheet.total_assets, sheet.total_liabilities, sheet.total_equity
)  # 1060.00 200.00 860.00
```

#### 250 Other long-term liabilities

A long repayment period does not necessarily imply interest. Consider a tenant’s refundable security deposit that the shop must return in three years.

- **2500 Other long-term liabilities (non-interest bearing)** — If the agreement bears no interest, the deposit is a long-term liability rather than rental income.

#### 260 Provisions and similiar items required by law

Suppose a lease requires the shop to restore the premises when it leaves. If past alterations have created a present obligation, the shop may need to estimate the future restoration cost.

- **2600 Long-term provisions** — Record a qualifying long-term provision when settlement is expected beyond the short term. A plan to renovate voluntarily does not by itself create an obligation.

### 28 Shareholder's equity

After borrowing, the shop has CHF 1,060 in assets and CHF 200 in debt. The remaining CHF 860 is equity. To explain why it differs from the original contribution, separate capital from accumulated results.

#### 280 Basic, shareholder or foundation capital

- **2800 Basic, shareholder or foundation capital** — The owner contributed CHF 1,000. The shop’s expenses reduced equity but did not alter the amount contributed.

EZstorages represents a credit balance with a negative sign. Negate the Capital balance to display the contribution as a positive amount, then add the signed result for the period.

```python
contributed = -await accounting.balance(capital)
result = reports.income_statement(await accounting.trial_balance()).net_income
print(contributed, result, contributed + result)  # 1000.00 -140.00 860.00
```

The result agrees with assets less liabilities. This check works here because there were no distributions or other changes in equity.

#### 290 Reserves and retained earnings, own capital shares and disposable profit {#retained-earnings}

A reserve identifies a component of equity, not a separate bank deposit. Its source and any restrictions on its use determine where it belongs.

- **2900 Statutory capital reserve** — Identify qualifying capital contributions beyond nominal share capital.
- **2950 Statutory retained earnings** — Show earnings set aside as required by law.
- **2955 Revaluation reserve** — Keep permitted revaluation increases separate from trading results.
- **2960 Voluntary retained earnings** — Identify profits retained by choice beyond required allocations.
- **2965 Own capital shares as negative items** — Deduct the company’s own shares from equity.
- **2970 Profit carried forward or loss carried forward as negative item** — Carry forward results from earlier periods, deducting accumulated losses.
- **2979 Annual profit or loss as negative items** — Show the [current year’s result](./accounts#income-statement). A loss reduces equity, as in the CHF 140 example above.

<!--@include: ../examples/end.md-->
