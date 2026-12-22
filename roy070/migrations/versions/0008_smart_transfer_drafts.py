"""Add user-bound Smart Transfer agent drafts."""

from alembic import op
import sqlalchemy as sa

revision = "0008_smart_transfer_drafts"
down_revision = "0007_deposits"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "smart_transfer_drafts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("source_account_id", sa.String(length=36), nullable=False),
        sa.Column("destination_account_id", sa.String(length=36), nullable=False),
        sa.Column("amount", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("description", sa.String(length=140), nullable=False, server_default=""),
        sa.Column("request_text", sa.Text(), nullable=True),
        sa.Column("idempotency_key", sa.String(length=80), nullable=False),
        sa.Column("transfer_id", sa.String(length=36), nullable=True),
        sa.Column("reference", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("requires_verification", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("amount > 0", name="ck_smart_transfer_draft_positive_amount"),
        sa.CheckConstraint(
            "status IN ('pending', 'verification_pending', 'completed', 'cancelled', 'expired')",
            name="ck_smart_transfer_draft_status",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_account_id"], ["accounts.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["destination_account_id"], ["accounts.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index("ix_smart_transfer_drafts_user_id", "smart_transfer_drafts", ["user_id"], unique=False)
    op.create_index("ix_smart_transfer_drafts_idempotency_key", "smart_transfer_drafts", ["idempotency_key"], unique=True)
    op.create_index("ix_smart_transfer_draft_user_created", "smart_transfer_drafts", ["user_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_smart_transfer_draft_user_created", table_name="smart_transfer_drafts")
    op.drop_index("ix_smart_transfer_drafts_idempotency_key", table_name="smart_transfer_drafts")
    op.drop_index("ix_smart_transfer_drafts_user_id", table_name="smart_transfer_drafts")
    op.drop_table("smart_transfer_drafts")
