from uuid import UUID
from sqlalchemy.orm import Mapped, mapped_column
from ezstorages.models.base import Base


class Account(Base):
    """Define an account in the database's chart."""

    __tablename__ = "bh_accounts"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str | None]
    _legacy_kind: Mapped[str] = mapped_column("kind", server_default="unclassified", deferred=True)
