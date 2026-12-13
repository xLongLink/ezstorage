# Cost of material, goods, services and energy costs

The shop can buy chairs in one month and sell them in another. If it charged the entire purchase to the first month, the later sale would show revenue without the cost of the chairs that earned it.

The shop therefore records chairs held for resale as **inventory**, an [asset](./assets#inventories-and-non-invoiced-services). When a chair sells, its recorded cost becomes an expense called **cost of sales**. This puts the revenue and the related cost in the same period.

<Concept src="/cost-of-materials.webp" alt="A worker wheels two sold chairs toward a delivery van. One chair with a price tag remains beside the register.">
  At CHF 30 per chair, the two sold chairs add CHF 60 to <strong>cost of sales</strong>. The remaining CHF 30 stays in <strong>inventory</strong>.
</Concept>

## Accounts in this class

### 4000 Cost of raw materials (manufacturing) {#raw-materials}

A workshop buys CHF 150 of timber and ends the month with CHF 40 unused. Assuming no opening stock or waste, it used CHF 110 in production. That amount measures materials consumed. Some may still be part of [unfinished chairs](./assets#inventories-and-non-invoiced-services).

### 4200 Cost of materials (trade) {#calculate-gross-profit}

When the shop resells finished chairs, it can trace the purchase cost directly to the units sold. There is no manufacturing stage in this example.

The shop buys three chairs for CHF 30 each, a total of CHF 90. It sells two for CHF 100 in total. This example leaves VAT out of both transactions so we can isolate the effect of inventory.

**Gross profit** is the amount left from net sales after deducting the cost of the goods sold. Only two chairs have sold, so the cost is 2 × CHF 30 = CHF 60. Gross profit is CHF 100 − CHF 60 = CHF 40.

<Flow :steps="[['Net sales', '100', 'bill'], ['Cost of sales', '60', 'store'], ['Gross profit', '40', 'coins']]" operators="−=" />

<!--@include: ../examples/start.md-->

::: details Run first: CHF 1,000 deposit
<!--@include: ../examples/opening.md-->
:::

```python
inventory = await accounting.create_account(code="inventory", kind="asset")
sales = await accounting.create_account(code="sales", kind="income")
cost = await accounting.create_account(code="cost-of-sales", kind="expense")

await accounting.transfer(
    debit=inventory,
    credit=bank,
    amount="90",
    date=date(2026, 1, 2),
    key="chairs:purchase",
    description="Buy three chairs",
)
await accounting.transfer(
    debit=bank,
    credit=sales,
    amount="100",
    date=date(2026, 1, 5),
    key="chairs:sale",
    description="Sell two chairs",
)
```

The sale above increased Bank and Sales, but Inventory still shows CHF 90. To remove the two chairs from stock, credit Inventory and debit Cost of sales for CHF 60. This entry does not affect cash because the shop already paid for the chairs.

```python
await accounting.transfer(
    debit=cost,
    credit=inventory,
    amount="60",
    date=date(2026, 1, 5),
    key="chairs:cost",
    description="Release the cost of two chairs",
)
net_sales = -await accounting.balance(sales)
print(net_sales - await accounting.balance(cost))  # 40.00
print(await accounting.balance(inventory))  # 30.00
```

Sales have a credit balance, so the minus sign displays revenue as a positive amount. Gross profit comes before [staff costs](./staff-costs) and [operating expenses](./operating-expenses).

::: warning Not implemented yet
**Automatic inventory valuation.** EZstorages records monetary amounts. Track quantities and calculate the cost of the units sold outside the ledger.
:::

### 4400 Cost of purchased services {#purchased-services}

The shop hires an upholsterer to finish a customer’s order. The CHF 25 invoice buys a specific service for that order. If the completed order earns CHF 100 and uses CHF 40 of materials, CHF 35 remains after these two costs, before staff and other expenses.

### 4500 Energy costs for the production

A separate meter shows that the workshop used 80 kilowatt-hours to run production machines. At CHF 0.25 per kilowatt-hour, production energy costs CHF 20. Electricity used to light the showroom belongs to [operating expenses](./operating-expenses#energy-and-disposal) instead.

<!--@include: ../examples/end.md-->
