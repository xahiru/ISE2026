"""Add Persona KYC submissions."""

from alembic import op
import sqlalchemy as sa

revision = "0009_persona_kyc"
down_revision = "0008_smart_transfer_drafts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "kyc_submissions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("inquiry_id", sa.String(length=64), nullable=True),
        sa.Column("reference_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("decision", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'declined', 'failed', 'expired', 'manual_review')",
            name="ck_kyc_submission_status",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("inquiry_id"),
    )
    op.create_index("ix_kyc_submission_user_id", "kyc_submissions", ["user_id"], unique=False)
    op.create_index("ix_kyc_submission_inquiry_id", "kyc_submissions", ["inquiry_id"], unique=True)
    op.create_index("ix_kyc_submission_user_created", "kyc_submissions", ["user_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_kyc_submission_user_created", table_name="kyc_submissions")
    op.drop_index("ix_kyc_submission_inquiry_id", table_name="kyc_submissions")
    op.drop_index("ix_kyc_submission_user_id", table_name="kyc_submissions")
    op.drop_table("kyc_submissions")
