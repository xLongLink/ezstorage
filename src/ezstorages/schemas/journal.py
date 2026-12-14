from typing import Annotated
from datetime import date
from pydantic import Field, BaseModel
from ezstorages.types import Text
from ezstorages.schemas.posting import Posting


class Journal(BaseModel, frozen=True, extra="forbid", str_strip_whitespace=True):
    """Describe an explicit posting request and its idempotency identity."""

    date: date
    description: Annotated[str, Field(min_length=1, max_length=4000)]
    key: Text
    postings: Annotated[tuple[Posting, ...], Field(min_length=2, max_length=10000)]
