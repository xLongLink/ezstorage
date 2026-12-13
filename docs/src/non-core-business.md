# Profit and loss from non-core business

Does the spare room pay for itself? Compare the rent earned with costs attributable to the room.

The **core business** is selling furniture. Letting the room is **non-core** because it is secondary, even though it earns monthly income. A property rental company would classify it differently.

<Concept src="/non-core-business.webp" alt="Beside the furniture showroom, a tenant exchanges an envelope for a room key. A mop and bucket stand in the rented room.">
  Furniture sales are the shop’s <strong>core business</strong>. Rent from the spare room less its cleaning costs gives the shop’s <strong>non-core result</strong>.
</Concept>

## Accounts in this class

- **7000 Non-core business revenues** — Six people each pay CHF 20 for a woodworking class.
- **7010 Non-core business expenses** — Materials are the class’s only cost.

<Equation :terms="[['Class fees', '120'], ['Materials', '45'], ['Profit', '75']]" operators="−=" />

- <strong id="measure-a-secondary-activity">7500 Revenues from operational real estate</strong> — In a separate example, the shop collects CHF 200 for January from a tenant in its own building.

For the room exercise, debit Bank and credit rental income. Tag both the receipt and the related costs with the [cost center](./operating-expenses#cost-centers) `room`.

<!--@include: ../examples/shop.md-->

::: details Python: Record the room rent

```python
from ezstorage import reports, schemas

rental = await accounting.create_account(code="room-rent", kind="income")
await accounting.transfer(
    debit=bank,
    credit=rental,
    amount="200",
    cost_center="room",
    date=date(2026, 1, 15),
    key="room:rent",
    description="Collect room rent",
)
print(await accounting.balance(rental))  # -200.00
```
:::

The credit is rent earned, before expenses.

- **7510 Expenses from operational real estate** — Cleaning costs CHF 50, the room’s only expense.

<Equation :terms="[['Room rent', '200'], ['Cleaning', '50'], ['Room profit', '150']]" operators="−=" />

::: details Python: Compare the room with the whole shop

```python
cleaning = await accounting.create_account(code="room-cleaning", kind="expense")
await accounting.transfer(
    debit=cleaning,
    credit=bank,
    amount="50",
    cost_center="room",
    date=date(2026, 1, 16),
    key="room:cleaning",
    description="Clean the rented room",
)

room = schemas.ReportFilter(cost_center="room")
activity = await accounting.trial_balance(room)
whole_shop = await accounting.trial_balance()
print(reports.income_statement(activity).net_income)  # 150.00
print(reports.income_statement(whole_shop).net_income)  # 30.00
```
:::

The shop also rents separate premises. That payment has no `room` tag, so only the whole-shop report includes it.

<Equation :terms="[['Room profit', '150'], ['Shop rent', '120'], ['Shop profit', '30']]" operators="−=" />

<!--@include: ../examples/end.md-->
