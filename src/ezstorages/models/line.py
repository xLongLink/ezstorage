from uuid import UUID
from sqlmodel import Field, SQLModel
from ezstorages import money
from sqlalchemy import BigInteger, CheckConstraint


def _amount(column: str) -> CheckConstraint:
    return CheckConstraint(
        f"{column} != 0 AND {column} = CAST({column} AS BIGINT) AND {column} BETWEEN -{money.MAX_UNITS} AND {money.MAX_UNITS}",
    )


class Line(SQLModel, table=True):
    """Store ordered postings in exact signed minor units."""

    __tablename__ = "lines"
    __table_args__ = (
        _amount("units"),
        _amount("foreign_units"),
        CheckConstraint("position >= 0"),
        CheckConstraint("length(account) BETWEEN 1 AND 255 AND account = trim(account)"),
        CheckConstraint("(currency IS NULL) = (foreign_units IS NULL)"),
        CheckConstraint("(units > 0) = (foreign_units > 0)"),
        CheckConstraint(
            "length(currency) = 3 "
            "AND substr(currency, 1, 1) BETWEEN 'A' AND 'Z' "
            "AND substr(currency, 2, 1) BETWEEN 'A' AND 'Z' "
            "AND substr(currency, 3, 1) BETWEEN 'A' AND 'Z'",
        ),
    )

    entry_id: UUID = Field(foreign_key="entries.id", primary_key=True)
    position: int = Field(primary_key=True)
    account: str = Field(index=True)
    units: int = Field(sa_type=BigInteger)
    currency: str | None = None
    foreign_units: int | None = Field(default=None, sa_type=BigInteger)
