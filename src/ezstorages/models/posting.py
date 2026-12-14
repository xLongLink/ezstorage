from uuid import UUID
from sqlmodel import Field, SQLModel
from sqlalchemy import BigInteger, CheckConstraint
from ezstorages.types import MAX_UNITS


class Posting(SQLModel, table=True):
    """Store an ordered account movement in signed minor units."""

    __tablename__ = "postings"
    __table_args__ = (
        CheckConstraint("position >= 0"),
        CheckConstraint("length(account) BETWEEN 1 AND 255 AND account = trim(account)"),
        CheckConstraint(
            f"units != 0 AND units = CAST(units AS BIGINT) AND units BETWEEN -{MAX_UNITS} AND {MAX_UNITS}",
        ),
    )

    entry_id: UUID = Field(foreign_key="entries.id", primary_key=True)
    position: int = Field(primary_key=True)
    account: str = Field(index=True)
    units: int = Field(sa_type=BigInteger)

    @property
    def amount(self) -> int:
        """Signed amount in minor units."""
        return self.units
