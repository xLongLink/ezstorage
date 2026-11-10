from datetime import datetime
from longlink import Audit
from sqlmodel import Field
from sqlalchemy import CheckConstraint


class Contact(Audit, table=True):
    """A customer, supplier, or both, retained when archived."""

    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_contact_name"),
        CheckConstraint(
            "role IN ('customer', 'supplier', 'both')", name="ck_contact_role"
        ),
    )

    # Contact details
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=255)
    role: str = Field(max_length=8)
    email: str | None = Field(default=None, max_length=254)
    tax_id: str | None = Field(default=None, max_length=100)
    billing_address: str | None = Field(default=None, max_length=2000)

    # Archive details
    archived_at: datetime | None = None
