import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

revision = "04c69b5c6c27"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create user profiles, customer invoices, and cash transactions."""

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column(
            "email", sqlmodel.sql.sqltypes.AutoString(length=254), nullable=False
        ),
        sa.Column(
            "avatar", sqlmodel.sql.sqltypes.AutoString(length=2048), nullable=False
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        if_not_exists=True,
    )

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
    """Remove cash transactions, customer invoices, and user profiles."""

    op.drop_table("transaction")
    op.drop_table("invoice")
    op.drop_table("users")
