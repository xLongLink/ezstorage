from typing import Annotated
from decimal import Decimal
from datetime import UTC, datetime
from pydantic import AfterValidator, BeforeValidator, StringConstraints
from ezstorages import money


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


type Text = Annotated[str, StringConstraints(min_length=1, max_length=255)]
type AccountCode = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=255)]
type Actor = Annotated[str, StringConstraints(strict=True, strip_whitespace=False, min_length=1, max_length=255, pattern=r"\S")]
type Currency = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]
type Amount = Annotated[Decimal, BeforeValidator(money.decimal)]
type RecordedAt = Annotated[datetime, AfterValidator(_as_utc)]
