from uuid import UUID
from typing import Annotated
from pydantic import Field, BaseModel, field_validator
from ezstorages.types import PORTABLE_TEXT, AccountingDate
from ezstorages.schemas.posting import Posting


class Journal(BaseModel, frozen=True, extra="forbid", str_strip_whitespace=True):
    """Describe an explicit posting request and its idempotency identity."""

    date: AccountingDate
    description: Annotated[str, Field(max_length=4000, pattern=PORTABLE_TEXT)] = ""
    id: UUID
    postings: Annotated[tuple[Posting, ...], Field(min_length=2, max_length=10000)]

    @field_validator("postings")
    @classmethod
    def _balanced(cls, postings: tuple[Posting, ...]) -> tuple[Posting, ...]:
        if sum(posting.amount for posting in postings) != 0:
            msg = "Postings must sum exactly to zero"
            raise ValueError(msg)
        return postings
