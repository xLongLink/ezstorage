from uuid import UUID
from ezstorages import money
from sqlalchemy import BigInteger, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from ezstorages.models.base import Base


class Line(Base):
    """Store ordered postings in exact signed minor units."""

    __tablename__ = "bh_lines"
    __table_args__ = (
        CheckConstraint(f"units != 0 AND units BETWEEN -{money.MAX_UNITS} AND {money.MAX_UNITS}", name="units"),
        CheckConstraint(
            "(currency IS NULL AND foreign_units IS NULL) OR "
            "(currency IS NOT NULL AND foreign_units IS NOT NULL "
            "AND length(currency) = 3 "
            "AND substr(currency, 1, 1) BETWEEN 'A' AND 'Z' "
            "AND substr(currency, 2, 1) BETWEEN 'A' AND 'Z' "
            "AND substr(currency, 3, 1) BETWEEN 'A' AND 'Z' "
            "AND foreign_units = CAST(foreign_units AS BIGINT) "
            f"AND foreign_units BETWEEN -{money.MAX_UNITS} AND {money.MAX_UNITS} "
            "AND ((units > 0 AND foreign_units > 0) OR (units < 0 AND foreign_units < 0)))",
            name="foreign_amount",
        ),
        CheckConstraint("position >= 0", name="position"),
    )
    entry_id: Mapped[UUID] = mapped_column(ForeignKey("bh_entries.id"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[UUID] = mapped_column(ForeignKey("bh_accounts.id"), index=True)
    units: Mapped[int] = mapped_column(BigInteger)
    _legacy_cost_center: Mapped[str | None] = mapped_column("cost_center", deferred=True)
    currency: Mapped[str | None]
    foreign_units: Mapped[int | None] = mapped_column(BigInteger)
