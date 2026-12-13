# Staff costs

Why does employing a carpenter cost more than the amount transferred on payday?

**Gross wages** are earnings before deductions. **Net pay** is what the employee receives. Only the employer’s own contributions add to gross wage expense.

<Concept src="/staff-costs.webp" alt="A carpenter receives a pay envelope. A payslip, coins and a separate insurance envelope sit on the workbench.">
  The carpenter receives <strong>net pay</strong>. The shop records <strong>gross wages</strong>, including the employee’s deductions, plus its own employer contributions.
</Concept>

## Accounts in this class

- <strong id="post-a-payslip">5000 Wages and salaries</strong> — The payslip includes one CHF 40 social insurance deduction.

<Equation :terms="[['Gross pay', '500'], ['Withheld', '40'], ['Net pay', '460']]" operators="−=" />

In one [compound entry](./sales#compound-journals), debit Wages for CHF 500. Credit Bank for net pay and a [liability](./liabilities-and-equity#other-current-liabilites) for the deduction.

<!--@include: ../examples/start.md-->

<!--@include: ../examples/opening.md-->

::: details Python: Post the payslip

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
:::

Bank falls to CHF 540. The CHF 40 credit remains due to the fund.

::: warning Not implemented yet
**Payroll calculation.** Use a payroll system to calculate deductions and employer contributions. EZstorages can post the resulting amounts.
:::

- **5700 Social securities and pension funds expenses** — The employer owes a further CHF 35.

<Equation :terms="[['Withheld', '40'], ['Employer', '35'], ['Fund due', '75']]" operators="+=" />

::: details Python: Add the employer contribution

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
:::

**Total cost: CHF 535** = CHF 460 paid + CHF 75 owed. Paying the fund debits the liability and credits Bank without another expense.

- **5800 Other staff expense** — A CHF 60 safety course is training, not wages.
- **5900 Purchased services expense** — An agency supplies staff time directed by the shop. [Outsourced upholstery](./cost-of-materials#purchased-services) buys a finished job instead.

<!--@include: ../examples/end.md-->
