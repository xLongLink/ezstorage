# Staff costs

The amount a carpenter receives on payday can be less than the cost of employing them. To see why, distinguish what the employee earns from what the employer pays on top of those earnings.

**Gross wages** are earnings before employee deductions. The shop pays part to the employee as **net pay** and withholds the rest for payment to other parties, such as a pension fund. The employer’s own contributions are an additional expense. The employee’s deductions are already part of gross wages.

<Concept src="/staff-costs.webp" alt="A carpenter receives a pay envelope. A payslip, coins and a separate insurance envelope sit on the workbench.">
  The carpenter receives <strong>net pay</strong>. The shop records <strong>gross wages</strong>, including the employee’s deductions, plus its own employer contributions.
</Concept>

## Accounts in this class

### 5000 Wages and salaries {#post-a-payslip}

Assume the payslip shows CHF 500 in gross wages and a single CHF 40 deduction for social insurance. Net pay is therefore CHF 500 − CHF 40 = CHF 460. The shop transfers CHF 460 to the carpenter and still owes CHF 40 to the fund.

<Flow :steps="[['Gross wages', '500', 'file'], ['Withheld', '40', 'lock'], ['Net pay', '460', 'wallet']]" operators="−=" />

Record the full wage expense as one debit in a [compound journal](./sales#compound-journals). The two credits reduce Bank by CHF 460 and create a CHF 40 [liability](./liabilities-and-equity#other-current-liabilites). This entry covers gross wages only; it excludes any employer contributions.

<!--@include: ../examples/start.md-->

::: details Run first: CHF 1,000 deposit
<!--@include: ../examples/opening.md-->
:::

```python
from ezstorage import schemas

wages = await accounting.create_account(code="wages", kind="expense")
fund = await accounting.create_account(code="fund-payable", kind="liability")
payslip = schemas.Journal(
    date=date(2026, 1, 31),
    key="pay:jan",
    description="January wages",
    postings=(
        schemas.Posting(account_id=wages.id, amount="500"),
        schemas.Posting(account_id=bank.id, amount="-460"),
        schemas.Posting(account_id=fund.id, amount="-40"),
    ),
)
await accounting.post(payslip)
print(await accounting.balance(wages))  # 500.00
print(await accounting.balance(bank))  # 540.00
print(await accounting.balance(fund))  # -40.00
```

Bank now holds CHF 1,000 − CHF 460 = CHF 540. The negative balance in the fund account represents the CHF 40 owed on behalf of the employee. Leave this amount unpaid while you record the employer’s share.

::: warning Not implemented yet
**Payroll calculation.** Use a payroll system to calculate deductions and employer contributions. EZstorages can post the resulting amounts.
:::

### 5700 Social securities and pension funds expenses

Suppose the payroll statement also specifies a CHF 35 employer contribution. The fund is now owed CHF 40 withheld from the employee plus CHF 35 from the shop. Only the second amount increases staff costs beyond gross wages.

<Flow :steps="[['Withheld', '40', 'wallet'], ['Employer', '35', 'building'], ['Fund due', '75', 'bill']]" operators="+=" />

```python
contributions = await accounting.create_account(code="5700", kind="expense")
await accounting.transfer(
    debit=contributions,
    credit=fund,
    amount="35.00",
    date=date(2026, 1, 31),
    key="employer:jan",
    description="Employer contribution",
)
staff_cost = await accounting.balance(wages) + await accounting.balance(contributions)
print(staff_cost)  # 535.00
print(await accounting.balance(fund))  # -75.00
```

The CHF 535 cost equals CHF 460 paid to the carpenter plus CHF 75 still due to the fund. When the shop pays the fund, debit the liability and credit Bank for CHF 75. This settles the debt without increasing expenses again.

### 5800 Other staff expense

A CHF 60 workshop safety course paid for by the employer benefits staff but is not part of the carpenter’s gross wages. Recording it separately lets the shop compare training costs with wages.

### 5900 Purchased services expense

An agency supplies a temporary carpenter for a week and invoices the shop for labour. The shop buys staff time and directs the work. By contrast, when it [contracts for a finished upholstery job](./cost-of-materials#purchased-services), it buys a specific result.

<!--@include: ../examples/end.md-->
