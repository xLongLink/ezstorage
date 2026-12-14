from uuid import UUID, uuid4
from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from ezstorages.models.base import Base


class Settings(Base):
    """Serialize accounting operations and identify the source of detached reports."""

    __tablename__ = "bh_ledgers"
    __table_args__ = (CheckConstraint("singleton = 1", name="singleton"),)
    singleton: Mapped[int] = mapped_column(primary_key=True, autoincrement=False, default=1)
    source_id: Mapped[UUID] = mapped_column(default=uuid4)
    currency: Mapped[str | None]
