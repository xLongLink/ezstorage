<script setup>
import BalanceLab from '../.vitepress/theme/BalanceLab.vue'
</script>

# Accounting fundamentals

Accounting tracks what a business owns, owes, earns and spends.

The owner deposits **CHF 1,000**. How much is left after rent?

<BalanceLab />

```python
capital = 1000
rent = 120
print(capital - rent)  # 880
```

## Cash and profit

The deposit comes from the owner, so it isn’t income. With no sales, rent leaves a loss.

<Flow :steps="[['Sales', '0', 'bill'], ['Rent', '120', 'building'], ['Profit', '−120', 'book']]" operators="−=" />

```python
sales = 0
print(sales - rent)  # -120
```

## Record a deposit {#post-your-first-journal}

Start with the owner’s first deposit, before paying rent. Bank tracks the cash received. Capital tracks how much the owner contributed.

`database` opens SQLite and `models` defines the tables. `AsyncSession` groups the changes. `Accounting` uses that session, a unique ledger ID from `uuid4()` and the name of the person recording the deposit.

Save this example as `deposit.py` and run `python deposit.py` with Python 3.12 or later. `asyncio.run()` starts the program. Each `await` waits for a database operation to finish.

<Flow :steps="[['Owner’s capital', 'CHF 1,000', 'wallet'], ['Bank balance', 'CHF 1,000', 'bank']]" />

<<< @/../examples/deposit.py

```text
Bank balance: 1000.00 CHF
```
