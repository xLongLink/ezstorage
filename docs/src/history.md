# Retries and corrections

If you lose confirmation, retry the request. If the recorded entry was wrong, reverse it.

```mermaid
flowchart LR
    original("January · Closed<br/>Original entry A<br/>Deposits +75<br/>Bank −60<br/>Fees −15") -->|Reversed by| reversal("1 February<br/>Reversal entry B<br/>Deposits −75<br/>Bank +60<br/>Fees +15"):::output
```

## Retry the same event

**Idempotency** means repeating an identical request returns the original entry. Keys are unique across the database. Retry with the same key, date, description and ordered postings. Reusing a key with different content raises `ValueError`.

This protection applies to journal entries. The host handles retries for its own business records.

## Lock reviewed dates

A **closed period** is an inclusive range of dates that rejects new postings. An identical retry still returns its original entry after the period is closed.

Closing a period does not calculate tax, post year-end entries or transfer income to equity. The host records any required adjustments before closing.

## Reverse without erasing

A **reversal** appends the original postings with opposite signs and links them to the original entry. The engine allows one reversal per entry. A reversal cannot precede its original and cannot be posted into a closed date range.

Suppose the host discovers that the [settlement](./postings#a-journal-can-have-more-than-two-sides) was recorded in error. Reversing it on 1 February restores Bank by EUR 60 and the deposit liability by EUR 75, while removing EUR 15 income. January stays unchanged.

Run this script beside `books.db` and `sqlite_setup.py` after [balances and reports](./reports). You can repeat it because the close, retry and reversal requests stay the same.

```python
from datetime import date
from ezstorages import Accounting, schemas
from sqlmodel import Session, create_engine
from sqlite_setup import configure_sqlite


def correct(books: Accounting) -> None:
    original = next(entry for entry in books.journal() if entry.key == "settlement:1")
    retry = schemas.Journal(
        date=original.date,
        key=original.key,
        description=original.description,
        postings=original.postings,
    )
    books.close_period(date(2026, 1, 1), date(2026, 1, 31))
    print("Same entry:", books.post(retry).id == original.id)

    try:
        books.post(retry.model_copy(update={"key": "settlement:late"}))
    except ValueError:
        print("New January entry rejected")

    reversal = books.reverse(
        original.id,
        date=date(2026, 2, 1),
        key="settlement:1:reverse",
        description="Settlement recorded in error",
    )
    print("Linked:", reversal.reversal_of == original.id)
    print("Bank at January end:", books.balance("bank", end=date(2026, 1, 31)))
    print("Bank after reversal:", books.balance("bank"))


engine = create_engine("sqlite:///./books.db")
configure_sqlite(engine)
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session)
        correct(books)
finally:
    engine.dispose()
```

To replace a mistaken transaction, reverse it and post the correct one with a new key in a permitted period. Both actions can share one transaction.

## Errors and transaction ownership

Invalid accounting state or amounts raise Python’s `ValueError`. Invalid schemas raise Pydantic’s `ValidationError`. Database errors propagate to the caller. Individual accounting writes use savepoints; they do not commit or roll back the host’s outer transaction.

An exception escaping `session.begin()` rolls back that transaction. Cancellation can invalidate a connection. Roll back the entire transaction and retry in a new session with the same event keys.
