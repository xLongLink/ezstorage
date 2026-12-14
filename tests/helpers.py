from uuid import UUID, uuid4
from typing import TypedDict
from datetime import date


class Sale(TypedDict):
    """Arguments for a cash sale."""

    id: UUID
    date: date
    description: str
    postings: tuple[tuple[str, int], ...]


def sale(event_id: UUID | None = None, amount: int = 1001) -> Sale:
    """Describe a cash sale shared by posting and transaction tests.

    Returns:
        A journal debiting Cash and crediting Sales.

    """
    return Sale(id=event_id or uuid4(), date=date(2026, 1, 1), description="Sale", postings=(("Cash", amount), ("Sales", -amount)))
