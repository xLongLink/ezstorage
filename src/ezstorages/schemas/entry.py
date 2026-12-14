from uuid import UUID
from ezstorages.types import RecordedAt
from ezstorages.schemas.journal import Journal


class Entry(Journal):
    """Expose a posted journal without persistence-model access."""

    id: UUID
    reversal_of: UUID | None = None
    recorded_at: RecordedAt
