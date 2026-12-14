from uuid import UUID
from sqlmodel import Field, SQLModel
from ezstorages import money
from sqlalchemy import BigInteger, CheckConstraint


class Line(SQLModel, table=True):
    """Store ordered postings in exact signed minor units."""

    __tablename__ = "lines"
    __table_args__ = (
        CheckConstraint("position >= 0"),
        CheckConstraint("(units > 0) = (foreign_units > 0)"),
        CheckConstraint("(currency IS NULL) = (foreign_units IS NULL)"),
        CheckConstraint("length(account) BETWEEN 1 AND 255 AND account = trim(account)"),
        CheckConstraint(
            f"units != 0 AND units = CAST(units AS BIGINT) AND units BETWEEN -{money.MAX_UNITS} AND {money.MAX_UNITS}",
        ),
        CheckConstraint(
            "foreign_units != 0 AND foreign_units = CAST(foreign_units AS BIGINT) "
            f"AND foreign_units BETWEEN -{money.MAX_UNITS} AND {money.MAX_UNITS}",
        ),
        CheckConstraint(
            "length(currency) = 3 "
            "AND substr(currency, 1, 1) BETWEEN 'A' AND 'Z' "
            "AND substr(currency, 2, 1) BETWEEN 'A' AND 'Z' "
            "AND substr(currency, 3, 1) BETWEEN 'A' AND 'Z'",
        ),
    )

    entry_id: UUID = Field(foreign_key="entries.id", primary_key=True)
    position: int = Field(primary_key=True)
    currency: str | None = None
    account: str = Field(index=True)
    units: int = Field(sa_type=BigInteger)
    foreign_units: int | None = Field(default=None, sa_type=BigInteger)
