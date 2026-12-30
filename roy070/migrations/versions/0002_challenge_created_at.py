"""Add creation timestamp and retry index to operation challenges."""

from alembic import op
import sqlalchemy as sa

revision = "0002_challenge_created_at"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "operation_challenges",
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_operation_challenges_reissue",
        "operation_challenges",
        ["user_id", "purpose", "target_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_operation_challenges_reissue", table_name="operation_challenges")
    op.drop_column("operation_challenges", "created_at")
