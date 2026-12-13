# Profit and loss from non-core business

The shop sells furniture and rents out a spare room. A single profit figure cannot tell the owner whether the room pays for itself. To answer that question, the shop must identify both the income and the costs attributable to the rental.

Selling furniture is the shop’s **core business**, its principal activity. The rental is a **non-core activity** because it is secondary, even though it earns income every month. For a business whose main purpose is letting property, rent would instead be core revenue.

<Concept src="/non-core-business.webp" alt="Beside the furniture showroom, a tenant exchanges an envelope for a room key. A mop and bucket stand in the rented room.">
  Furniture sales are the shop’s <strong>core business</strong>. Rent from the spare room less its cleaning costs gives the shop’s <strong>non-core result</strong>.
</Concept>

## Accounts in this class

### 7000 Non-core business revenues

Suppose the shop occasionally runs paid woodworking classes as a secondary business. Six participants each pay CHF 20. The classes earn CHF 120, which the owner can assess separately from furniture sales.

### 7010 Non-core business expenses

If materials for those classes cost CHF 45 and there are no other related costs, the activity contributes CHF 120 − CHF 45 = CHF 75. The following ledger exercise considers a different secondary activity: letting part of the shop’s property.

### 7500 Revenues from operational real estate {#measure-a-secondary-activity}

Assume the spare room is part of a building the shop owns. It earns CHF 200 for January and collects it on January 15. Debit Bank and credit rental revenue. The shop also rents separate premises for its own use.

Tag the receipt with the [cost center](./operating-expenses#cost-centers) `room` so the shop can identify the income attributable to this space.

<!--@include: ../examples/shop.md-->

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

The credit shows the full rent earned. It does not yet tell us what the shop retained after costs.

### 7510 Expenses from operational real estate

Assume the only cost attributable to the room is CHF 50 for cleaning. Assign the same `room` label to the payment. The difference between the rent and cleaning cost is CHF 150.

<Flow :steps="[['Room rent', '200', 'building'], ['Cleaning', '50', 'bill'], ['Room profit', '150', 'coins']]" operators="−=" />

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

The shop also paid CHF 120 for its own premises. That payment has no `room` tag, so the filtered report excludes it. With no other activity in this example, the whole business earns CHF 150 − CHF 120 = CHF 30. The two reports differ because they cover different activities.

<!--@include: ../examples/end.md-->
