"""Add simulated external deposits and deposit ledger entries."""

from alembic import op
import sqlalchemy as sa

revision = "0007_deposits"
down_revision = "0006_password_recovery"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "deposits",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("reference", sa.String(length=32), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("amount", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("external_bank", sa.String(length=120), nullable=False, server_default="External bank"),
        sa.Column("idempotency_key", sa.String(length=80), nullable=False),
        sa.Column("simulate_failure", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("failure_reason", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("settled_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("amount > 0", name="ck_deposits_positive_amount"),
        sa.CheckConstraint("status IN ('pending', 'completed', 'failed')", name="ck_deposits_status"),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
        sa.UniqueConstraint("reference"),
    )
    op.create_index("ix_deposits_reference", "deposits", ["reference"], unique=True)
    op.create_index("ix_deposits_user_id", "deposits", ["user_id"], unique=False)
    op.create_index("ix_deposits_account_id", "deposits", ["account_id"], unique=False)
    op.create_index("ix_deposits_user_created", "deposits", ["user_id", "created_at"], unique=False)
    op.create_index("ix_deposits_account_created", "deposits", ["account_id", "created_at"], unique=False)

    op.drop_constraint("ck_ledger_entry_type", "ledger_entries", type_="check")
    op.create_check_constraint(
        "ck_ledger_entry_type", "ledger_entries",
        "entry_type IN ('opening', 'transfer', 'adjustment', 'deposit')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_ledger_entry_type", "ledger_entries", type_="check")
    op.create_check_constraint(
        "ck_ledger_entry_type", "ledger_entries",
        "entry_type IN ('opening', 'transfer', 'adjustment')",
    )
    op.drop_index("ix_deposits_account_created", table_name="deposits")
    op.drop_index("ix_deposits_user_created", table_name="deposits")
    op.drop_index("ix_deposits_account_id", table_name="deposits")
    op.drop_index("ix_deposits_user_id", table_name="deposits")
    op.drop_index("ix_deposits_reference", table_name="deposits")
    op.drop_table("deposits")
