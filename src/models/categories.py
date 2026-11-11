from longlink import Audit
from sqlmodel import Field
from sqlalchemy import CheckConstraint


class Category(Audit, table=True):
    """A simple label for classifying external cash receipts and spending."""

    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_category_name"),
    )

    # Category details
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, unique=True)
