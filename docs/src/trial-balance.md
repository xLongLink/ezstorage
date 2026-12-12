# Trial balance

A trial balance lists every account. Across the whole ledger, total debits must equal total credits.

## Compare the accounts

The [example ledger](#open-a-temporary-ledger) records a CHF 1,000 deposit and CHF 120 rent. Bank appears on both sides because money came in and went out.

<svg class="lesson" viewBox="0 0 420 178" role="img" aria-label="Bank: 1,000 debit and 120 credit, leaving 880. Capital: 1,000 credit. Rent: 120 debit.">
  <rect class="debit-box" x="107" y="12" width="90" height="152" rx="8"/>
  <rect class="credit-box" x="207" y="12" width="90" height="152" rx="8"/>
  <text x="16" y="39">Account</text><text x="16" y="78">Bank</text><text x="16" y="114">Capital</text><text x="16" y="150">Rent</text>
  <g text-anchor="end">
    <text x="182" y="39">Debit</text><text x="182" y="78">1,000</text><text x="182" y="114">0</text><text x="182" y="150">120</text>
    <text x="282" y="39">Credit</text><text x="282" y="78">120</text><text x="282" y="114">1,000</text><text x="282" y="150">0</text>
    <text x="402" y="39">Balance</text><text x="402" y="78">880</text><text x="402" y="114">−1,000</text><text x="402" y="150">120</text>
  </g>
  <path class="trace" d="M16 52H404"/>
</svg>

```python
balances = await accounting.trial_balance()
for row in balances:
    print(row.account.name, row.debit, row.credit, row.net)
```

## Check the totals

Add each column. The deposit and the rent each contribute to both totals.

<svg class="lesson" viewBox="0 0 420 146" role="img" aria-label="A level scale shows CHF 1,120 of debits balancing CHF 1,120 of credits.">
  <path d="M210 18V130M178 130H242M93 30H327M93 30L26 86H160ZM327 30L260 86H394Z" fill="none" stroke="currentColor" stroke-width="2"/>
  <circle cx="210" cy="30" r="6" fill="var(--vp-c-text-1)"/>
  <rect class="debit-box" x="24" y="86" width="138" height="40" rx="9"/>
  <rect class="credit-box" x="258" y="86" width="138" height="40" rx="9"/>
  <g text-anchor="middle">
    <text x="93" y="21">Debits</text><text x="327" y="21">Credits</text>
    <text class="plus" x="93" y="112">1,120</text><text class="minus" x="327" y="112">1,120</text>
  </g>
</svg>

```python
debits = sum(row.debit for row in balances)
credits = sum(row.credit for row in balances)
print(debits - credits)  # 0.00
```

Equal totals can’t tell you if rent went to the wrong account. Check the [general ledger](./reports) for that.

## Print and save a trial balance

With the [console tools](./reports#print-the-journal) installed, print the totals you just checked. Redirect the output to save a text copy.

<Flow :steps="[['Accounts', '3 balances', 'book'], ['Table', 'Terminal', 'balance'], ['Text copy', 'report.txt', 'file']]" />

```python
from contextlib import redirect_stdout
from ezstorages import console

console.trial_balance(balances)
with open("report.txt", "w", encoding="utf-8") as file:
    with redirect_stdout(file):
        console.trial_balance(balances)
```

<!--@include: ../examples/start.md-->

<!--@include: ../examples/opening.md-->

<!--@include: ../examples/rent.md-->

<!--@include: ../examples/end.md-->
