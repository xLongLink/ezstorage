from uuid import UUID, uuid4
from sqlmodel import Field, SQLModel
from sqlalchemy import CheckConstraint


class Settings(SQLModel, table=True):
    """Serialize accounting operations and identify the source of detached reports."""

    __tablename__ = "ledger_settings"
    __table_args__ = (CheckConstraint("singleton = 1"),)

    singleton: int = Field(default=1, primary_key=True, sa_column_kwargs={"autoincrement": False})
    source_id: UUID = Field(default_factory=uuid4)
    currency: str | None = None
