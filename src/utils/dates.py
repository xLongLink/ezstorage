from fastapi import HTTPException
from datetime import UTC, date, datetime


def validate_completed_date(value: date) -> None:
    """Require completed cash movements to be dated today or earlier in UTC."""

    if value > datetime.now(UTC).date():
        raise HTTPException(
            status_code=422,
            detail="Completed movement date cannot be in the future (UTC)",
        )
