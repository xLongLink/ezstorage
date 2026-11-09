# Revision ID: 04c69b5c6c27
# Revises: 20260713_0001
# Create Date: 2026-11-09 19:48:52.503339
import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

revision = "04c69b5c6c27"
down_revision = "20260713_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Apply this migration."""

    op.create_table(
        "invoice",
        sa.Column("created_at", sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
        sa.Column("updated_at", sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
        sa.Column("created_id", sa.Uuid(), nullable=False),
        sa.Column("updated_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "number", sqlmodel.sql.sqltypes.AutoString(length=100), nullable=False
        ),
        sa.Column("due_on", sa.Date(), nullable=False),
        sa.Column(
            "customer", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False
        ),
        sa.Column("issued_on", sa.Date(), nullable=False),
        sa.Column("amount_cents", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("amount_cents > 0"),
        sa.CheckConstraint("due_on >= issued_on"),
        sa.ForeignKeyConstraint(["created_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["updated_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("number"),
    )
    op.create_table(
        "transaction",
        sa.Column("created_at", sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
        sa.Column("updated_at", sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
        sa.Column("created_id", sa.Uuid(), nullable=False),
        sa.Column("updated_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column(
            "direction", sqlmodel.sql.sqltypes.AutoString(length=3), nullable=False
        ),
        sa.Column("invoice_id", sa.Integer(), nullable=True),
        sa.Column(
            "description", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False
        ),
        sa.Column("amount_cents", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("direction IN ('in', 'out')"),
        sa.CheckConstraint("invoice_id IS NULL OR direction = 'in'"),
        sa.CheckConstraint("amount_cents > 0"),
        sa.ForeignKeyConstraint(["created_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoice.id"]),
        sa.ForeignKeyConstraint(["updated_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("invoice_id"),
    )


def downgrade() -> None:
    """Revert this migration."""

    op.drop_table("transaction")
    op.drop_table("invoice")
