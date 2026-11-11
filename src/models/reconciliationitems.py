from sqlmodel import Field, SQLModel
from sqlalchemy import CheckConstraint, UniqueConstraint


class ReconciliationItem(SQLModel, table=True):
    """Retain the cash movements selected for each statement check."""

    __table_args__ = (
        CheckConstraint(
            "(transaction_id IS NOT NULL AND transfer_id IS NULL) OR "
            "(transaction_id IS NULL AND transfer_id IS NOT NULL)",
            name="ck_reconciliationitem_movement",
        ),
        UniqueConstraint("reconciliation_id", "transaction_id"),
        UniqueConstraint("reconciliation_id", "transfer_id"),
    )

    # Statement allocation
    id: int | None = Field(default=None, primary_key=True)
    transfer_id: int | None = Field(default=None, foreign_key="transfer.id", index=True)
    transaction_id: int | None = Field(
        default=None, foreign_key="transaction.id", index=True
    )
    reconciliation_id: int = Field(foreign_key="reconciliation.id", index=True)
