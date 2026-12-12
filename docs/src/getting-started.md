# First Python example

Install with Python 3.12+:

```sh
python -m pip install "ezstorages>=0.1.1"
```

## Check the bank balance {#post-your-first-journal}

After a CHF 1,000 deposit:

```python
print(await accounting.balance(bank))  # 1000.00
```

::: details Run the full example from scratch
Copy this into a Python file and run it. Each run starts fresh.

<<< @/../examples/deposit.py

```text
Bank balance: 1000.00 CHF
```
:::
