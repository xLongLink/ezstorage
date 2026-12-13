<SectionIntro>

# Retries and corrections

Prevent duplicate entries and correct mistakes while preserving the original record.

</SectionIntro>

After inspecting the [reports](./reports), consider two different failures: a lost response and a recorded mistake. A lost response needs a retry, not a second entry. A mistake needs a new correcting entry, not an edit to posted history.

<Principle kind="history" />

## Retry the same event

**Idempotency** means repeating an identical request returns the original entry. Keys are unique across the database. Retry with the same key, actor, date, description and ordered postings. Different content or a different actor raises `ValueError`.

This protection applies to journal entries, not to initialization, account creation or the host’s own business records.

## Lock reviewed dates

A **closed period** is an inclusive range of dates that rejects new postings. An identical retry still returns its original entry after the period is closed.

Closing a period does not calculate tax, post year-end entries or transfer income to equity. The host records any required adjustments before closing.

## Reverse without erasing

A **reversal** appends the original postings with opposite signs and links them to the original entry. The engine allows one reversal per entry. A reversal cannot precede its original and cannot be posted into a closed date range.

Suppose the host discovers that the [settlement](./postings#a-journal-can-have-more-than-two-sides) was recorded in error. Reversing it on 1 February restores Bank by EUR 60 and the deposit liability by EUR 75, while removing EUR 15 income. January stays unchanged.

Run this script after the earlier examples. It closes January, verifies a retry, rejects a new January entry, and reverses the settlement in February. It can be repeated: the close, retry and reversal requests are identical.

<CodeExample>

```python
from datetime import date
from ezstorage import Accounting, database, schemas
from sqlalchemy.orm import Session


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
    bank = next(account for account in books.chart() if account.code == "bank")
    january = schemas.ReportFilter(end=date(2026, 1, 31))
    print("Bank at January end:", books.balance(bank, january))
    print("Bank after reversal:", books.balance(bank))


engine = database.create_engine("sqlite:///./books.db")
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        correct(books)
finally:
    engine.dispose()
```

<template #console>

```text
Same entry: True
New January entry rejected
Linked: True
Bank at January end: 5.00
Bank after reversal: 65.00
```

</template>
</CodeExample>

To replace a mistaken transaction, reverse it and post the correct one with a new key in a permitted period. Both actions can share one transaction.

## Errors and transaction ownership

Invalid accounting state or amounts raise Python’s `ValueError`. Invalid schemas raise Pydantic’s `ValidationError`. Database errors propagate to the caller. Individual accounting writes use savepoints; they do not commit or roll back the host’s outer transaction.

In both APIs, the host decides whether to recover or roll back. An exception escaping `session.begin()` rolls back that transaction. Cancellation can invalidate a connection: roll back the entire transaction and retry with a new session and the same event keys.

Next, connect these rules to [host-owned sessions and business records](./integration).
