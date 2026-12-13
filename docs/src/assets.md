# Assets

What does a furniture shop gain when it spends cash on chairs and tools?

Both are **assets**: resources the shop controls that can provide future benefits. The chairs are **inventory**, goods held for sale. The tools help the shop earn repair fees over several years.

<Concept src="/furniture-shop.webp" alt="An open cash register and two chairs with price tags stand beside a workbench fitted with a vise and woodworking tools.">
  Cash and chairs held for sale are <strong>current assets</strong>. The workbench and tools the shop uses for years are <strong>non-current assets</strong>.
</Concept>

An **account** tracks one item. A **ledger** brings together the accounts of one **accounting entity**: a business or project that keeps its own books.

This [optional Swiss SME course](./swiss) uses a numbered chart. The host chooses each code and kind. For example, `1020` and `bank` are alternative codes for the same purpose.

## 10 Current assets

Current assets include cash and resources the shop expects to collect, sell or use within a year or its normal operating cycle.

### 100 Cash and cash equivalents {#cash-and-cash-equivalents}

- **1000 Cash on hand** — Notes and coins in the till.
- **1020 Cash at bank (incl. Postfinance)** — Money held in the shop’s bank account.
- **1045 Credit cards / debit cards** — Card receipts awaiting settlement. The later bank transfer is not a second sale.

The owner deposits 1,000 Swiss francs (CHF) into the shop’s empty bank account. The shop gains cash, but earns no revenue. The money is the owner’s contribution to [equity](./liabilities-and-equity).

<strong id="post-your-first-journal">Double entry</strong> records each transaction in at least two accounts. Each amount recorded in an account is a **posting**. Debits and credits must be equal in total. EZstorages records debits as positive and credits as negative, so the postings sum to zero.

<Flow :steps="[['Credit Capital', '−CHF 1,000', 'wallet'], ['Debit Bank', '+CHF 1,000', 'bank']]" />

Add this opening deposit to the [practice script](./swiss#practice-script). Each `create_account()` call adds a bookkeeping account to the same shop ledger. Bank tracks the shop’s cash at the bank. Capital tracks the owner’s investment. One `transfer()` records both sides of the deposit.

```python
from datetime import date

bank = accounting.create_account(code="1020", name="Bank", kind="cash")
capital = accounting.create_account(code="2800", name="Capital", kind="equity")

accounting.transfer(
    debit=bank,
    credit=capital,
    amount="1000.00",
    date=date(2025, 12, 31),
    key="capital",
    description="Owner deposit",
)
print(accounting.balance(bank))  # 1000.00
```

Bank now holds CHF 1,000. The credit increases Capital by the same amount. Keep this block for every exercise. The date sets the accounting period and the key identifies [retries](./sales#idempotent-retries).

### 106 Current assets with a stock exchange price

Listed shares fall from CHF 500 to CHF 470. A separate CHF 30 adjustment preserves the original cost.

- **1060 Securities (with stock exchange price)** — Original investment.
- **1069 Accumulated valuation adjustments on securities** — A credit reduces the asset without creating a debt.

### 110 Trade receivables / Accounts receivable {#trade-receivables}

A **receivable** is a right to collect money. Suppose the shop expects a CHF 10 shortfall on a CHF 100 [customer invoice](./sales#post-a-tax-inclusive-invoice).

- **1100 Trade receivables / Accounts receivable** — Full amount billed until settlement or write-off.
- **1109 Accumulated value adjustments on trade receivables** — Estimated losses on open invoices.

<Equation :terms="[['Invoice', '100'], ['Shortfall', '10'], ['Expected', '90']]" operators="−=" />

```python
from ezstorage import money

invoice = money.decimal("100.00")
estimated_shortfall = money.decimal("10.00")
print(invoice - estimated_shortfall)  # 90.00
```

The estimate changes the reported asset. The customer still owes CHF 100.

### 114 Other current receivables

Classify claims outside customer sales by who owes the shop and why.

- **1140 Advances and loans** — For example, CHF 200 repayable by an employee.
- **1149 Accumulated value adjustments on advances and loans** — Estimated losses on those advances.
- **1170 Input Tax VAT on cost of materials, goods, services, energy** — Recoverable value added tax (VAT) on inputs such as timber.
- **1171 Input Tax VAT on investments and other operating costs** — Recoverable VAT on equipment or overheads.
- **1176 Withholding tax receivable** — Tax withheld from income that the shop can reclaim.
- **1179 Tax at source on wages and salaries receivable / Withholding tax on …** — Payroll tax overpayments due back.
- **1180 Receivables from social security and pension funds** — Reimbursements due to the shop.
- **1190 Other current receivables** — For example, a deposit refundable next month.
- **1199 Accumulated value adjustments on other current receivables** — Estimated losses on other claims.

### 120 Inventories and non-invoiced services {#inventories-and-non-invoiced-services}

Count goods the shop controls and distinguish their stage of completion.

- **1200 Inventories** — Chairs purchased for resale, at cost.
- **1250 Goods in consignment** — Goods still controlled by the shop but offered by another dealer.
- **1260 Finished goods** — Workshop chairs ready to sell.
- **1270 Unfinished goods** — Partly assembled chairs.
- **1280 Non-invoiced services** — Qualifying work performed but not yet billed.

Three chairs cost CHF 30 each. Selling two leaves one at cost.

```python
from ezstorage import money

received, sold = 3, 2
unit_cost = money.decimal("30.00")
print((received - sold) * unit_cost)  # 30.00
```

The other CHF 60 becomes [cost of sales](./cost-of-materials#calculate-gross-profit). The shop tracks quantities outside the ledger.

### 130 Accrued income and prepaid expenses {#prepayments}

A CHF 360 premium covers January through March equally. By January 31, one month of coverage has expired.

- **1300 Accrued income and prepaid expenses** — Unused coverage is prepaid. Interest earned but not yet received is accrued income.

<Equation :terms="[['Premium', '360'], ['January', '120'], ['Prepaid', '240']]" operators="−=" />

## 14 Non-current assets

These resources serve the shop beyond the short term.

### 140 Financial assets

A three-year loan of CHF 2,000 is an asset for the lender and a [liability for the borrower](./liabilities-and-equity#borrow-chf-200).

- **1400 Securities** — Long-term investments.
- **1409 Accumulated value adjustment on securities** — Reductions in their recorded value.
- **1440 Loans** — Principal lent, excluding interest.
- **1441 Mortgages** — Loans secured by property.
- **1449 Accumulated value adjustment on loans and mortgages** — Expected shortfalls on repayments.

### 148 Shareholdings

A lasting stake in a supplier gives ownership rather than a right to repayment.

- **1480 Shareholdings** — Cost of the stake.
- **1489 Accumulated value adjustments on shareholdings** — Reductions in its value.

### 150 Movable tangible fixed assets

Each pair records an item’s cost and the cumulative reduction in its value.

- **1500 Machinery** — Production machines, such as a panel saw.
- **1509 Accumulated depreciation and value adjustments on machinery** — Cumulative charges on machinery.
- **1510 Equipment and facilities** — Workshop fittings and tools kept for repeated use.
- **1519 Accumulated depreciation and value adjustments on equipment and facilities** — Cumulative charges on fittings and tools.
- **1520 Office equipment (incl. ICT)** — Computers and other office equipment.
- **1529 Accumulated depreciation and value adjustemnts on office equipment (incl. ICT)** — Cumulative charges against office equipment.
- **1530 Vehicles** — Delivery vans and other vehicles the shop owns.
- **1539 Accumulated depreciation and value adjustments on vehicles** — Cumulative charges against those vehicles.
- **1590 Other movable tangible assets** — Other durable movable items.
- **1599 Accumulated depreciation and value adjustments on other movable tangible assets** — The related cumulative charges on those items.

<strong id="straight-line-depreciation">Straight-line depreciation</strong> spreads cost less **residual value** (estimated resale proceeds) evenly over useful life. A CHF 110 tool bought in March should sell for CHF 10 after three months.

<Equation :terms="[['Cost', '110'], ['Residual', '10'], ['To allocate', '100']]" operators="−=" />

::: details Python: Buy the tool and calculate monthly charges

```python
from datetime import date
from ezstorage import calculations

tool = accounting.create_account(code="tool", name="Tool", kind="asset")
accounting.transfer(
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
:::

Divide CHF 100 by three. The last charge absorbs the extra cent so the total is exact. The schedule alone posts nothing.

Debit depreciation expense and credit **accumulated depreciation** (1519). Adding that negative credit balance to cost (1510) gives the tool’s **book value**.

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

::: details Python: Post the charges and check book value

```python
from datetime import date

expense = accounting.create_account(
    code="depreciation", name="Depreciation", kind="expense"
)
accumulated = accounting.create_account(
    code="accumulated-depreciation", name="Accumulated depreciation", kind="asset"
)

for month, charge in enumerate(charges, start=3):
    accounting.transfer(
        debit=expense,
        credit=accumulated,
        amount=charge,
        date=date(2026, month, 1),
        key=f"tool:42:2026:{month}",
        description="Monthly depreciation",
    )
    cost = accounting.balance(tool)
    print(cost + accounting.balance(accumulated))  # 76.67, 43.34, 10.00
```
:::

May’s CHF 10 is the remaining book value, not cash from a sale.

### 160 Immovable tangible fixed assets

Buildings have limited useful lives. Land ordinarily does not, so separate the two costs.

- **1600 Land and buildings** — Separate acquisition costs.
- **1609 Accumulated depreciation and value adjustments on land and buildings** — Building depreciation and applicable property write-downs.

### 170 Intangible assets

A right can provide benefits without a physical object, as with a three-year design licence.

- **1700 Patents, know-how, licences, trademarks, rights, development costs** — Qualifying costs of identifiable rights.
- **1709 Accumulated depreciation and value adjustments on patents, know-how, licences, trademarks, development costs** — Amortization spreads a right’s cost over its finite life. Record other reductions here too.
- **1770 Goodwill** — In an acquisition, the excess paid over identifiable net assets.
- **1779 Accumulated depreciation and value adjustments on goodwill** — Subsequent reductions in goodwill.

### 180 Non-paid up basic, shareholder or foundation capital

<Equation :terms="[['Subscribed', '10,000'], ['Paid', '8,000'], ['Unpaid', '2,000']]" operators="−=" />

- **1850 Non-paid up basic, shareholder or foundation capital** — Only CHF 8,000 reached Bank. The shareholder still owes CHF 2,000.
