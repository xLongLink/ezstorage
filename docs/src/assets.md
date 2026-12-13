<script setup>
import BalanceLab from '../.vitepress/theme/BalanceLab.vue'
</script>

# Assets

A furniture shop pays cash for chairs to sell and tools to repair furniture. What does the shop have in return?

The chairs and tools are **assets**: resources the shop controls that can provide future economic benefits. The chairs are **inventory**, goods the shop holds for sale. The tools help the shop earn income from repairs.

The distinction depends on how the shop expects to use each asset. It expects to turn the chairs into cash during its normal cycle of buying and selling goods, so they are **current assets**. It plans to keep the tools for several years, so they are **non-current assets**.

<Concept src="/furniture-shop.webp" alt="An open cash register and two chairs with price tags stand beside a workbench fitted with a vise and woodworking tools.">
  Cash and chairs held for sale are <strong>current assets</strong>. The workbench and tools the shop uses for years are <strong>non-current assets</strong>.
</Concept>

## Accounts in this class

The Swiss SME chart of accounts assigns a number to each account. For example, 1020 identifies money at the bank. The examples use short codes such as `bank` for readability. EZstorages creates only the accounts you request with `create_account()`.

### 10 Current assets

Which resources can the shop use to pay its bills? Start with cash, then consider what the shop expects to collect, sell or use within a year or its normal operating cycle.

#### 100 Cash and cash equivalents {#cash-and-cash-equivalents}

- **1000 Cash on hand** — Count notes and coins in the till at the end of the day.
- **1020 Cash at bank (incl. Postfinance)** — Compare deposits and withdrawals with the bank statement.
- **1045 Credit cards / debit cards** — Track card receipts awaiting settlement. When the provider transfers the funds to Bank, the sale has already been recorded.

##### Cash at bank: accounting fundamentals {#accounting-fundamentals}

To understand the shop’s finances, we need to know both how much money it has and why that amount changed. An **account** records changes in one item, such as cash at the bank. A **ledger** brings the accounts together. Each chapter uses the same shop but starts with a fresh ledger so you can run it independently.

Suppose the shop starts with no cash. The owner deposits 1,000 Swiss francs (CHF) and the shop pays CHF 120 in rent. With no other payments, the closing bank balance is the deposit less the rent.

<BalanceLab />

```python
capital = 1000
rent = 120
print(capital - rent)  # 880
```

##### Cash and profit

At the original rent of CHF 120, the shop has CHF 880 left. Did it earn CHF 880? The owner supplied the money in exchange for a stake in the business. That contribution increases the owner’s capital, not the shop’s income.

**Profit** is income less expenses for a period. The shop earned no income and used CHF 120 worth of rented space. Its result is therefore a loss of CHF 120, even though the bank balance is positive.

<Flow :steps="[['Sales', '0', 'bill'], ['Rent', '120', 'building'], ['Profit', '−120', 'book']]" operators="−=" />

```python
sales = 0
print(sales - rent)  # -120
```

##### Record a deposit {#post-your-first-journal}

The deposit answers two questions: what did the shop receive, and where did it come from? The Bank account records the cash received. The Capital account records the owner’s contribution.

In **double-entry accounting**, each transaction affects at least two accounts. A **posting** is the amount recorded in one account. A debit is a posting on the left side of an account and a credit is a posting on the right. Which side increases the balance depends on the type of account.

Here, a debit increases Bank by CHF 1,000 and a credit increases Capital by the same amount. Total debits must equal total credits. EZstorages represents debits as positive and credits as negative, so the signed amounts sum to zero.

<!--@include: ../examples/start.md-->

<!--@include: ../examples/opening.md-->

<!--@include: ../examples/rent.md-->

##### General ledger

To find out when the shop paid rent, read the **journal**, which lists transactions by date. To see how that payment changed the bank balance, read the **general ledger**, which groups postings by account. Both views use the same entries.

##### Date ranges

The change **during January** and the balance **on January 31** answer different questions. The shop paid CHF 120 in January and received nothing that month, so the change was −CHF 120. The balance also includes December’s CHF 1,000 deposit: CHF 1,000 − CHF 120 = CHF 880.

<svg class="lesson" viewBox="0 0 420 196" role="img" aria-label="A December deposit of 1000 and January rent of 120 give January activity of minus 120 but a closing bank balance of 880.">
  <text x="20" y="30">Dec · deposit</text><text x="208" y="30">Jan · rent</text>
  <text x="20" y="57" class="plus">+1,000</text><text x="208" y="57" class="minus">−120</text>
  <path class="trace" d="M184 14V180"/>
  <rect class="credit-box" x="196" y="76" width="209" height="40" rx="6"/>
  <rect class="debit-box" x="15" y="134" width="390" height="40" rx="6"/>
  <text x="208" y="101">Jan only</text><text x="389" y="101" text-anchor="end">−120</text>
  <text x="29" y="159">Through Jan 31</text><text x="389" y="159" text-anchor="end">+880</text>
</svg>

```python
from ezstorage import schemas

filters = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
closing = schemas.ReportFilter(end=filters.end)

print(await accounting.balance(bank, filters))  # -120.00
print(await accounting.balance(bank, closing))  # 880.00
```

`filters` includes both January 1 and January 31. `closing` omits the start date, so it also includes the deposit that funded January’s payment.

##### Journal

Read the journal to see which came first: the owner’s deposit or the rent payment.

<Flow :steps="[['Dec 31', 'Deposit', 'wallet'], ['Jan 10', 'Rent', 'building']]" />

```python
entries = await accounting.journal()
for entry in entries:
    print(entry.date, entry.description)
```

##### Running balance

The **opening balance** is the amount in Bank just before January begins. Pass the full journal to `general_ledger()` so it can calculate that balance from December’s deposit. The report then adds each January posting to the previous balance to produce a running balance.

<Flow :steps="[['Opening', '1,000', 'bank'], ['Jan 10 · Rent', '120', 'building'], ['Closing', '880', 'bank']]" operators="−=" />

```python
from ezstorage import reports

accounts = await accounting.chart()
ledgers = reports.general_ledger(entries, accounts, filters)
cash = next(row for row in ledgers if row.account.id == bank.id)
print(cash.opening)  # 1000.00
for line in cash.lines:
    print(line.date, line.amount, line.balance)  # 2026-01-10 -120.00 880.00
```

##### Print the journal

Use the optional [console tables](./api#console-tables) to show account names instead of IDs when reviewing rent.

<Flow :steps="[['Account ID', '8b7a…', 'book'], ['Printed label', 'Bank', 'bank']]" />

```python
from ezstorage import console

labels = {account.id: account.name or account.code for account in accounts}
console.journal(entries, account_labels=labels)
```

#### 106 Current assets with a stock exchange price

Suppose the shop holds listed shares for short-term investment. If it records a fall from CHF 500 to CHF 470 through a separate adjustment, the original cost stays visible. The adjustment reduces the reported asset by CHF 30.

- **1060 Securities (with stock exchange price)** — Record the investment itself.
- **1069 Accumulated valuation adjustments on securities** — Accumulate reductions in its recorded value. A credit here offsets the related asset rather than creating a debt.

#### 110 Trade receivables / Accounts receivable {#trade-receivables}

A customer takes delivery today but pays next month. The shop now has a **receivable**, a right to collect money. If it expects to collect only CHF 90 of a CHF 100 invoice, it can show the claim and the CHF 10 estimated shortfall separately.

- **1100 Trade receivables / Accounts receivable** — Keep the full amount billed to the customer until settlement or write-off.
- **1109 Accumulated value adjustments on trade receivables** — Reduce the amount reported as collectible without changing the invoice.

The following calculation uses positive amounts for the invoice and the estimated shortfall, both in francs. It estimates the asset’s value without posting a payment.

```python
invoice = 100
estimated_shortfall = 10
print(invoice - estimated_shortfall)  # 90
```

The customer still owes CHF 100. For the entry that creates the claim, see [posting a tax-inclusive invoice](./sales#post-a-tax-inclusive-invoice).

#### 114 Other current receivables

A claim need not come from a sale. Identify who owes the shop money and why. For example, a CHF 200 advance repayable by an employee is a claim on the employee, not a customer invoice.

- **1140 Advances and loans** — Record short-term amounts advanced with a right to repayment.
- **1149 Accumulated value adjustments on advances and loans** — Show the portion of those advances unlikely to be recovered.
- **1170 Input Tax VAT on cost of materials, goods, services, energy** — Track recoverable value added tax (VAT) on production inputs, such as timber.
- **1171 Input Tax VAT on investments and other operating costs** — Separate recoverable VAT on equipment and other operating costs from VAT on production inputs.
- **1176 Withholding tax receivable** — Record tax withheld from income the shop received when it has a right to reclaim it.
- **1179 Tax at source on wages and salaries receivable / Withholding tax on …** — Track recoverable payroll tax amounts, such as an overpayment to the authority.
- **1180 Receivables from social security and pension funds** — Record reimbursements due from insurance or pension institutions.
- **1190 Other current receivables** — Use for other short-term claims, such as a refundable deposit due next month.
- **1199 Accumulated value adjustments on other current receivables** — Offset estimated losses on those other claims.

#### 120 Inventories and non-invoiced services {#inventories-and-non-invoiced-services}

A physical count tells the shop how many chairs it holds. To value them, it must also determine which goods it controls and how far production has progressed.

- **1200 Inventories** — Include chairs purchased for resale at their recorded cost, not their selling price.
- **1250 Goods in consignment** — Track goods the shop still controls while another dealer offers them for sale.
- **1260 Finished goods** — Include completed chairs made in the workshop and ready to sell.
- **1270 Unfinished goods** — Keep partially assembled chairs separate from finished stock.
- **1280 Non-invoiced services** — Track qualifying work performed for customers but not yet billed.

For three identical chairs costing CHF 30 each, selling two leaves one chair. The quantity remaining times the unit cost gives the value still held.

```python
received, sold, unit_cost = 3, 2, 30
print((received - sold) * unit_cost)  # 30
```

The other CHF 60 belongs to [cost of sales](./cost-of-materials#calculate-gross-profit). This calculation assumes equal unit costs; the ledger does not determine which units were sold.

#### 130 Accrued income and prepaid expenses {#prepayments}

A payment can cover more than one period. Suppose the shop pays CHF 360 on January 1 for equal insurance coverage in January, February and March. At January 31, only CHF 120 has expired.

- **1300 Accrued income and prepaid expenses** — Carry the remaining CHF 240 as a prepaid expense. This account also covers accrued income, such as interest already earned but not yet received.

<Flow :steps="[['Premium', '360', 'bill'], ['January', '120', 'book'], ['Prepaid', '240', 'wallet']]" operators="−=" />

### 14 Non-current assets

For resources the shop plans to keep beyond the short term, distinguish rights to future payments, ownership interests and assets used in the business.

#### 140 Financial assets

When the shop lends CHF 2,000 for three years, it exchanges cash for a right to repayment. The principal is an asset of the lender and a [liability of the borrower](./liabilities-and-equity#borrow-chf-200).

- **1400 Securities** — Record securities intended as long-term investments.
- **1409 Accumulated value adjustment on securities** — Show reductions in the recorded value of those securities.
- **1440 Loans** — Track principal lent to others, separately from interest earned.
- **1441 Mortgages** — Identify loans secured by real estate.
- **1449 Accumulated value adjustment on loans and mortgages** — Reduce the reported value of loans and mortgages for expected shortfalls.

#### 148 Shareholdings

Buying a lasting stake in a supplier gives the shop an ownership interest. Unlike a loan, this investment does not entitle it to repayment of a fixed principal.

- **1480 Shareholdings** — Record the investment in the other business.
- **1489 Accumulated value adjustments on shareholdings** — Show reductions in the recorded value of that stake separately.

#### 150 Movable tangible fixed assets

The shop uses these physical assets repeatedly and can move them between premises. Each cost account has a corresponding account for accumulated depreciation and other reductions in value.

- **1500 Machinery** — Production machines, such as a panel saw.
- **1509 Accumulated depreciation and value adjustments on machinery** — Reductions in the carrying value of machinery.
- **1510 Equipment and facilities** — Workshop fittings and tools kept for repeated use.
- **1519 Accumulated depreciation and value adjustments on equipment and facilities** — The cumulative reduction in the value of those fittings and tools.
- **1520 Office equipment (incl. ICT)** — Computers and other office equipment.
- **1529 Accumulated depreciation and value adjustemnts on office equipment (incl. ICT)** — Cumulative charges against office equipment.
- **1530 Vehicles** — Delivery vans and other vehicles the shop owns.
- **1539 Accumulated depreciation and value adjustments on vehicles** — Cumulative charges against those vehicles.
- **1590 Other movable tangible assets** — Other durable movable items outside the categories above.
- **1599 Accumulated depreciation and value adjustments on other movable tangible assets** — The related cumulative charges on those items.

##### Straight-line depreciation

In March the shop pays CHF 110 for a tool it expects to use for three months. The payment occurs once, but the tool helps the shop earn income in all three months. **Depreciation** allocates the cost of using the tool to those periods. The shop keeps the purchase cost in 1510 and accumulates the monthly charges in 1519.

The shop expects to sell the tool for CHF 10 at the end of its useful life. This estimate is its **residual value**. The straight-line method divides the purchase cost less the residual value by the number of periods of use. Here the shop allocates CHF 110 − CHF 10 = CHF 100 over three months.

<Flow :steps="[['Cost', '110', 'bill'], ['Resale value', '10', 'cash'], ['To allocate', '100', 'book']]" operators="−=" />

```python
from ezstorage import calculations

tool = await accounting.create_account(code="tool", name="Tool", kind="asset")
await accounting.transfer(
    debit=tool,
    credit=bank,
    amount="110.00",
    date=date(2026, 3, 1),
    key="tool:42",
    description="Buy a tool",
)
charges = calculations.straight_line_depreciation("110.00", "10.00", 3)
print(*charges)  # 33.33 33.33 33.34
```

##### Post each charge

Three charges of CHF 33.33 would total only CHF 99.99. The final charge is CHF 33.34 so the schedule allocates exactly CHF 100. Calculating the schedule does not record the expenses.

Each month, debit the expense and credit **accumulated depreciation**, an account that offsets the tool’s original cost. The remaining amount is the tool’s **book value**. After March it is CHF 110 − CHF 33.33 = CHF 76.67. The code adds the signed credit balance because it is already negative.

<svg class="lesson" viewBox="0 0 420 202" role="img" aria-label="Book value falls from 110 to 76.67 in March, 43.34 in April and 10 in May.">
  <path d="M18 158H402M18 148H402" class="trace"/>
  <path fill="var(--inflow)" d="M20 48H84V148H20ZM125 81.33H189V148H125ZM230 114.66H294V148H230Z"/>
  <path fill="var(--credit)" d="M20 148H84V158H20ZM125 148H189V158H125ZM230 148H294V158H230ZM335 148H399V158H335Z"/>
  <path class="trace" d="M84 48H125V81M189 81H230V115M294 115H335V148"/>
  <g text-anchor="middle">
    <text x="52" y="37">110.00</text><text x="157" y="70">76.67</text>
    <text x="262" y="104">43.34</text><text x="367" y="137">10.00</text>
    <text x="52" y="184">Cost</text><text x="157" y="184">March</text>
    <text x="262" y="184">April</text><text x="367" y="184">May</text>
  </g>
</svg>

```python
expense = await accounting.create_account(
    code="depreciation", name="Depreciation", kind="expense"
)
accumulated = await accounting.create_account(
    code="accumulated-depreciation", name="Accumulated depreciation", kind="asset"
)

for month, charge in enumerate(charges, start=3):
    await accounting.transfer(
        debit=expense,
        credit=accumulated,
        amount=charge,
        date=date(2026, month, 1),
        key=f"tool:42:2026:{month}",
        description="Monthly depreciation",
    )
    cost = await accounting.balance(tool)
    print(cost + await accounting.balance(accumulated))  # 76.67, 43.34, 10.00
```

After May, the tool remains recorded at CHF 110 and the offsetting account carries a CHF 100 credit. The resulting CHF 10 is the estimated residual value, not cash received from a sale.

#### 160 Immovable tangible fixed assets

If the shop buys its premises, distinguish the building from the land. A building has a limited useful life, whereas land ordinarily has no foreseeable limit on its useful life.

- **1600 Land and buildings** — Record acquisition costs, keeping the land and building amounts identifiable.
- **1609 Accumulated depreciation and value adjustments on land and buildings** — Record accumulated building depreciation and any applicable reductions in property value.

#### 170 Intangible assets

A purchased right can provide benefits without a physical object. A three-year licence, for instance, gives the shop permission to use a design for a limited time.

- **1700 Patents, know-how, licences, trademarks, rights, development costs** — Record qualifying identifiable rights and costs that meet the criteria for recognition as assets.
- **1709 Accumulated depreciation and value adjustments on patents, know-how, licences, trademarks, development costs** — Track amortization, the allocation of a finite-lived right’s cost over its useful life, and other reductions in value.
- **1770 Goodwill** — In a business acquisition, goodwill can arise when the price exceeds the value assigned to identifiable assets less liabilities.
- **1779 Accumulated depreciation and value adjustments on goodwill** — Track subsequent reductions in recognized goodwill separately.

#### 180 Non-paid up basic, shareholder or foundation capital

A shareholder may agree to contribute more than the company has received. Suppose the shareholder subscribes CHF 10,000 and pays CHF 8,000.

- **1850 Non-paid up basic, shareholder or foundation capital** — The unpaid CHF 2,000 is a claim on the shareholder. Only CHF 8,000 is available in Bank.

<!--@include: ../examples/end.md-->
