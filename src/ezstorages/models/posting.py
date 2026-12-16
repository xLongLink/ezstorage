from uuid import UUID
from sqlmodel import Field, SQLModel
from sqlalchemy import Column, BigInteger, CheckConstraint
from ezstorages.types import MAX_UNITS, MAX_ACCOUNT_LENGTH, major_units


class Posting(SQLModel, table=True):
    """Store an ordered account movement in signed minor units."""

    __tablename__ = "accounting_postings"
    __table_args__ = (
        CheckConstraint("position >= 0"),
        CheckConstraint(f"length(account) BETWEEN 1 AND {MAX_ACCOUNT_LENGTH} AND account = trim(account)"),
        CheckConstraint(
            f"units != 0 AND units = CAST(units AS BIGINT) AND units BETWEEN -{MAX_UNITS} AND {MAX_UNITS}",
        ),
    )

    entry_id: UUID = Field(foreign_key="accounting_entries.id", primary_key=True)
    position: int = Field(primary_key=True)
    account: str = Field(index=True)
    amount: int = Field(sa_column=Column("units", BigInteger, nullable=False))

    def __str__(self) -> str:
        """Summarize the posting.

        Returns:
            The account code and signed amount in major units.

        """
        return f"Posting(account={self.account!r}, amount={major_units(self.amount)})"
