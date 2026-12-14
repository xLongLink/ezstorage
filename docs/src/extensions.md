# Extend records

Keep business data in your application. When a [payment](./integration) and its entry share a UUID, use `ledger.entry(payment.id)` to retrieve the entry.

## Attach a document

To link a receipt to an entry, define a table in your application. Continue the payment example with the same `engine` and `payment_id`.

```python
class EntryDocument(SQLModel, table=True):
    entry_id: UUID = Field(primary_key=True, foreign_key="accounting_entries.id")
    document_id: UUID = Field(primary_key=True)

SQLModel.metadata.create_all(engine)
receipt_id = uuid4()

with Session(engine) as session, session.begin():
    session.add(EntryDocument(entry_id=payment_id, document_id=receipt_id))
```

The foreign key requires an existing entry. The combined primary key prevents duplicate links. If the receipt arrives with the payment, add the link in the same transaction after `transfer()`.
