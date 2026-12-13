# EZstorages

EZstorages is a double-entry accounting library for Python 3.12+.
One database holds one set of books. A [LongLink Solution](https://longlink.dev)
or standalone host decides which company, restaurant, building or project
keeps those books.

## Design

- DO keep common operations easy to read at the call site.
- DO use typed inputs, immutable results, and actionable errors.
- DO share one posting path for simple transfers and compound journals.
- DO expose the synchronous API through `ezstorage` and host sessions through `ezstorage.asyncio`.
- DO keep calculation, persistence, and terminal rendering independent.
- DON'T build abstractions for hypothetical extensions.
- DON'T put industry workflows or a LongLink dependency in the engine.

## Integration

- DO support SQLite/aiosqlite and PostgreSQL/asyncpg equally.
- DO accept host-owned SQLAlchemy and SQLModel async sessions.
- DO leave authorization and database selection to the host.
- DO let the host choose the chart and map business events to postings.
- DON'T seed accounts, infer account kinds from codes or impose tax rules.
- DO let the host own transactions, schema creation, and Alembic revisions.
- DO check [the SDK](https://github.com/xLongLink/longlink/tree/main/sdk) or `../longlink/sdk` before changing integration contracts.
- DON'T commit, close, or roll back a caller's outer transaction.

## Accounting

- DO use a separate database for each independent set of books.
- DO enforce one settings row and database-wide account codes and retry keys.
- DO preserve report provenance when results leave the database.
- DON'T add organization or ledger selectors to the accounting API.
- DO preserve source currencies and exact base amounts.
- DO require nonzero postings that sum to zero in minor units.
- DO check identical retries before enforcing closed-period locks.
- DO preserve the actor, original postings, and reversal links.
- DON'T accept floats or silently round posting inputs.
- DON'T edit posted history to correct a mistake.

## Feature development

- DO state the accounting rule and work through an independent example first.
- DO compare relevant open-source implementations and tests before adding major features.
- DO implement the simplest suitable behavior independently and respect source licenses.
- DO test invariants, edge cases, concurrency, retries, rollback, and database isolation where relevant.
- DO review the result for duplicated rules, unnecessary dependencies, and extra public API.

Use [Beancount](https://github.com/beancount/beancount) and
[hledger](https://github.com/simonmichael/hledger) for ledger and reporting
ideas, [GnuCash](https://github.com/Gnucash/gnucash) for reconciliation,
[ERPNext](https://github.com/frappe/erpnext) and
[Odoo](https://github.com/odoo/odoo) for fiscal periods and tax,
[Frappe Books](https://github.com/frappe/books) and
[Django Ledger](https://github.com/arrobalytics/django-ledger) for workflows,
and [TigerBeetle](https://github.com/tigerbeetle/tigerbeetle) for transaction guarantees.

## Presentation and documentation

- DO isolate Rich imports in the console module and support plain terminals.
- DO teach the generic API independently of the optional Swiss SME lessons.
- DO show expected results alongside runnable Python examples.
- DO explain each new concept in `docs/src` with a practical example, a formula, and a diagram where useful.
- DON'T print implicitly or require console dependencies to use reports.
- DON'T document proposed behavior as available.

### Teaching style

- DO use clear, precise academic language and a neutral instructional tone.
- DO define technical terms on first use and link to prerequisite lessons.
- DO build from familiar concepts to more advanced ones in logical steps.
- DO state the assumptions, units, time period, and meaning of each variable.
- DO develop one idea per paragraph and explain how it leads to the next.
- DO explain why a rule applies and how the inputs determine the result.
- DO work through the amounts before showing code and interpret the output.
- DON'T repeat the same explanation in the introduction, caption, and example.
- DO motivate definitions, formulas, and library mechanisms with a practical decision.
- DO vary the facts of a worked example when this helps readers apply the rule independently.
- DO distinguish accounting principles from EZstorages conventions and assumptions specific to an example.

## Verification

Run `uv sync --locked`, `uv run ruff format --check .`, `uv run ruff check .`,
`uv run ty check`, `uv run python -m pytest`, and `uv build`. Set `DATABASE_URL`
to a disposable PostgreSQL database for the full suite. Run `npm ci` and
`npm run build` from `docs/` for VitePress changes.

## Swiss SME chart of accounts (2023)

Source: Mattle, Helbling and Pfaff, *Chart of accounts for education and SME*,
pages 2–3. © [veb.ch](https://www.veb.ch/kontenrahmen), Zürich.

- DO preserve the printed hierarchy when using this chart.
- DON'T infer groups from code prefixes. For example, `1850` belongs to `180`.

Four-digit codes are accounts. Classes 3–9 list accounts directly.
The labels below retain the source spelling and ellipses.



### 1 ASSETS

#### 10 Current assets

- 100 Cash and cash equivalents
  - 1000 Cash on hand
  - 1020 Cash at bank (incl. Postfinance)
  - 1045 Credit cards / debit cards
- 106 Current assets with a stock exchange price
  - 1060 Securities (with stock exchange price)
  - 1069 Accumulated valuation adjustments on securities
- 110 Trade receivables / Accounts receivable
  - 1100 Trade receivables / Accounts receivable
  - 1109 Accumulated value adjustments on trade receivables
- 114 Other current receivables
  - 1140 Advances and loans
  - 1149 Accumulated value adjustments on advances and loans
  - 1170 Input Tax VAT on cost of materials, goods, services, energy
  - 1171 Input Tax VAT on investments and other operating costs
  - 1176 Withholding tax receivable
  - 1179 Tax at source on wages and salaries receivable / Withholding tax on …
  - 1180 Receivables from social security and pension funds
  - 1190 Other current receivables
  - 1199 Accumulated value adjustments on other current receivables
- 120 Inventories and non-invoiced services
  - 1200 Inventories
  - 1250 Goods in consignment
  - 1260 Finished goods
  - 1270 Unfinished goods
  - 1280 Non-invoiced services
- 130 Accrued income and prepaid expenses
  - 1300 Accrued income and prepaid expenses

#### 14 Non-current assets

- 140 Financial assets
  - 1400 Securities
  - 1409 Accumulated value adjustment on securities
  - 1440 Loans
  - 1441 Mortgages
  - 1449 Accumulated value adjustment on loans and mortgages
- 148 Shareholdings
  - 1480 Shareholdings
  - 1489 Accumulated value adjustments on shareholdings
- 150 Movable tangible fixed assets
  - 1500 Machinery
  - 1509 Accumulated depreciation and value adjustments on machinery
  - 1510 Equipment and facilities
  - 1519 Accumulated depreciation and value adjustments on equipment and facilities
  - 1520 Office equipment (incl. ICT)
  - 1529 Accumulated depreciation and value adjustemnts on office equipment (incl. ICT)
  - 1530 Vehicles
  - 1539 Accumulated depreciation and value adjustments on vehicles
  - 1590 Other movable tangible assets
  - 1599 Accumulated depreciation and value adjustments on other movable tangible assets
- 160 Immovable tangible fixed assets
  - 1600 Land and buildings
  - 1609 Accumulated depreciation and value adjustments on land and buildings
- 170 Intangible assets
  - 1700 Patents, know-how, licences, trademarks, rights, development costs
  - 1709 Accumulated depreciation and value adjustments on patents, know-how, licences, trademarks, development costs
  - 1770 Goodwill
  - 1779 Accumulated depreciation and value adjustments on goodwill
- 180 Non-paid up basic, shareholder or foundation capital
  - 1850 Non-paid up basic, shareholder or foundation capital

### 2 LIABILITIES AND EQUITY

#### 20 Current liabilities

- 200 Trade creditors / Accounts payable
  - 2000 Trade creditors / Accounts payable
  - 2030 Prepayments received
- 210 Current interest-bearing liabilites
  - 2100 Bank borrowings and overdrafts
  - 2120 Liabilities from finance leasing transactions
  - 2140 Other current interest-bearing liabilities
- 220 Other current liabilites
  - 2200 VAT owed
  - 2201 VAT according to VAT report
  - 2206 Withholding tax owed
  - 2208 Direct taxes
  - 2209 Tax at source on wages and salaries owed / Withholding tax on …
  - 2210 Other current liabilites (non-interest-bearing)
  - 2269 Dividends payable
  - 2270 Social security and pension funds owed
- 230 Deferred income and accrued expenses
  - 2300 Deferred income and accrued expenses
  - 2330 Short-term provisions

#### 24 Non-current liabiliies

- 240 Long-term interest-bearing liabilities
  - 2400 Bank borrowings and overdrafts
  - 2420 Liabilities from finance leasing transactions
  - 2430 Debentures
  - 2450 Loans
  - 2451 Mortgages
- 250 Other long-term liabilities
  - 2500 Other long-term liabilities (non-interest bearing)
- 260 Provisions and similiar items required by law
  - 2600 Long-term provisions

#### 28 Shareholder's equity

- 280 Basic, shareholder or foundation capital
  - 2800 Basic, shareholder or foundation capital
- 290 Reserves and retained earnings, own capital shares and disposable profit
  - 2900 Statutory capital reserve
  - 2950 Statutory retained earnings
  - 2955 Revaluation reserve
  - 2960 Voluntary retained earnings
  - 2965 Own capital shares as negative items
  - 2970 Profit carried forward or loss carried forward as negative item
  - 2979 Annual profit or loss as negative items

### 3 NET PROCEEDS FROM SALES OF GOODS AND SERVICES

- 3000 Revenues from sales of products (manufacturing)
- 3200 Revenues from sales of goods (trade)
- 3400 Revenues from services
- 3600 Other operating income
- 3700 internal production of tangible fixed assets
- 3710 Internal consumption
- 3800 Reduction in revenues
- 3805 Losses from bad debts, changes in value adjustments on trade receivables
- 3809 VAT net tax rate
- 3860 Changes in warranty provision
- 3900 Changes of inventories of finished goods
- 3901 Changes of inventories of unfinished goods
- 3940 Changes of inventories of non-invoiced services

### 4 COST OF MATERIAL, GOODS, SERVICES AND ENERGY COSTS

- 4000 Cost of raw materials (manufacturing)
- 4200 Cost of materials (trade)
- 4400 Cost of purchased services
- 4500 Energy costs for the production

### 5 STAFF COSTS

- 5000 Wages and salaries
- 5700 Social securities and pension funds expenses
- 5800 Other staff expense
- 5900 Purchased services expense

### 6 OTHER OPERATING EXPENSES, DEPRECIATIONS AND VALUE ADJUSTMENTS, FINANCIAL RESULT

- 6000 Rent and associated expenses
- 6100 Maintenance and repair expenses, replacement of movable tangible assets
- 6105 Leasing expense for movable tangible assets
- 6200 Vehicle and transportation expenses
- 6260 Leasing expense and rental of vehicles
- 6300 Insurance expense
- 6400 Energy and disposal expenses
- 6500 Administrative expense
- 6570 IT and computing expenses, including leasing
- 6600 Advertising expense
- 6700 Other operational expense
- 6800 Depreciation and value adjustments on capital assets items
- 6900 Financial expense
- 6950 Financial income

### 7 PROFIT AND LOSS FROM NON-CORE BUSINESS

- 7000 Non-core business revenues
- 7010 Non-core business expenses
- 7500 Revenues from operational real estate
- 7510 Expenses from operational real estate

### 8 NON-OPERATIONAL, EXTRAORDINARY, NON-RECURRING OR PRIOR-PERIOD EXPENSES AND INCOME

- 8000 Non-operational expense
- 8100 Non-operational income
- 8500 Extraordinary, non-recurring or prior-period expense
- 8510 Extraordinary, non-recurring or prior-period income
- 8900 Direct taxes

### 9 ACCOUNTS

- 9200 Annual profit or annual loss
