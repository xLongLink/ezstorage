from datetime import date
from pydantic import BaseModel
from ezstorages.types import RecordedAt


class ClosedPeriod(BaseModel, frozen=True, extra="forbid", from_attributes=True):
    """Record an inclusive posting lock."""

    start: date
    end: date
    recorded_at: RecordedAt
