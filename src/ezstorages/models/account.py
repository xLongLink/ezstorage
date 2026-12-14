from uuid import UUID
from sqlmodel import Field, SQLModel


class Account(SQLModel, table=True):
    """Define an account in the database's chart."""

    __tablename__ = "accounts"

    id: UUID = Field(primary_key=True)
    code: str = Field(unique=True)
    name: str | None = None
