"""Add one-time password recovery challenges."""

from alembic import op
import sqlalchemy as sa

revision = "0006_password_recovery"
down_revision = "0005_read_only_assistant"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "password_recovery_challenges",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("attempts >= 0", name="ck_password_recovery_attempts"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_password_recovery_challenges_user_id", "password_recovery_challenges", ["user_id"], unique=False)
    op.create_index("ix_password_recovery_user_created", "password_recovery_challenges", ["user_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_password_recovery_user_created", table_name="password_recovery_challenges")
    op.drop_index("ix_password_recovery_challenges_user_id", table_name="password_recovery_challenges")
    op.drop_table("password_recovery_challenges")
