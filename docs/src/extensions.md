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

## Reference a posting

A single expense can span several departments. To assign a department to one line, reference both the entry UUID and the line's zero-based position.

```python
from sqlalchemy import ForeignKeyConstraint

class PostingDepartment(SQLModel, table=True):
    __table_args__ = (
        ForeignKeyConstraint(
            ["entry_id", "position"],
            ["accounting_postings.entry_id", "accounting_postings.position"],
        ),
    )
    entry_id: UUID = Field(primary_key=True)
    position: int = Field(primary_key=True)
    department: str
```

For a period approval, reference `accounting_closed_periods.start`. Use [migrations](./databases#migrations) to add application tables to an existing database.
