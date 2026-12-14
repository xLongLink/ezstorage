from uuid import UUID
from typing import Annotated
from datetime import date
from pydantic import Field, BaseModel, field_validator
from ezstorages.schemas.posting import Posting


class Journal(BaseModel, frozen=True, extra="forbid", str_strip_whitespace=True):
    """Describe an explicit posting request and its idempotency identity."""

    date: date
    description: Annotated[str, Field(min_length=1, max_length=4000)]
    id: UUID
    postings: Annotated[tuple[Posting, ...], Field(min_length=2, max_length=10000)]

    @field_validator("postings")
    @classmethod
    def _balanced(cls, postings: tuple[Posting, ...]) -> tuple[Posting, ...]:
        if sum(posting.amount for posting in postings) != 0:
            msg = "Postings must sum exactly to zero"
            raise ValueError(msg)
        return postings
