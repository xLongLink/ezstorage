## Finish the example

Close the practice ledger after running the lesson. Its data disappears when the connection closes.

<Flow :steps="[['Session', 'Close', 'book'], ['Temporary data', 'Discard', 'store']]" />

```python
await session.close()
await engine.dispose()
```
