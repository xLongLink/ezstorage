# Cost of material, goods, services and energy costs

When does a chair become an expense?

Until sold, the chair is **inventory**, an [asset](./assets#inventories-and-non-invoiced-services). At sale, its recorded cost becomes **cost of sales**, matching the expense to the revenue it helped earn.

<Concept src="/cost-of-materials.webp" alt="A worker wheels two sold chairs toward a delivery van. One chair with a price tag remains beside the register.">
  At CHF 30 per chair, the two sold chairs add CHF 60 to <strong>cost of sales</strong>. The remaining CHF 30 stays in <strong>inventory</strong>.
</Concept>

## Accounts in this class

- <strong id="raw-materials">4000 Cost of raw materials (manufacturing)</strong> — With no opening stock or waste, CHF 150 of timber purchased less CHF 40 unused means CHF 110 consumed. Some may be in [unfinished chairs](./assets#inventories-and-non-invoiced-services).
- <strong id="calculate-gross-profit">4200 Cost of materials (trade)</strong> — For resale, use the purchase cost of the units sold.

The shop buys three chairs for CHF 30 each and sells two for CHF 100 in total. Ignore VAT.

<Equation :terms="[['Purchased', '90'], ['Two sold', '60'], ['In stock', '30']]" operators="−=" />

**Gross profit** deducts only the cost of the chairs sold from net sales.

<Equation :terms="[['Net sales', '100'], ['Cost of sales', '60'], ['Gross profit', '40']]" operators="−=" />

<!--@include: ../examples/start.md-->

<!--@include: ../examples/opening.md-->

::: details Python: Buy three chairs and sell two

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
:::

Recording the sale leaves Inventory at CHF 90. To release the two chairs’ cost, debit Cost of sales and credit Inventory. No cash moves again.

::: details Python: Release their cost and check gross profit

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
:::

Negating the sales credit displays revenue as positive. The CHF 40 is before [staff costs](./staff-costs) and [operating expenses](./operating-expenses).

::: warning Not implemented yet
**Automatic inventory valuation.** EZstorages records monetary amounts. Track quantities and calculate the cost of the units sold outside the ledger.
:::

- <strong id="purchased-services">4400 Cost of purchased services</strong> — A CHF 100 order less CHF 40 of materials and CHF 25 of outsourced upholstery leaves CHF 35 before other costs.
- **4500 Energy costs for the production** — Machines use 80 kWh × CHF 0.25 = CHF 20. Showroom lighting belongs to [operating expenses](./operating-expenses#energy-and-disposal).

<!--@include: ../examples/end.md-->
