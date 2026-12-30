"""Initial FINN banking schema with PostgreSQL constraints and append-only guards."""

from alembic import op
import sqlalchemy as sa
from app.database import Base
import app.models  # noqa: F401

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    # The challenge table is created explicitly at its original shape so later
    # revisions can add columns without mutating this initial migration.
    tables = [table for table in Base.metadata.sorted_tables if table.name not in {"operation_challenges", "statement_imports", "statement_transactions", "assistant_conversations", "assistant_messages", "password_recovery_challenges", "deposits", "smart_transfer_drafts", "kyc_submissions"}]
    Base.metadata.create_all(bind=bind, tables=tables)
    # This field belongs to revision 0003, even though the current ORM model knows about it.
    op.drop_column("transfers", "requires_verification")
    op.create_table(
        "operation_challenges",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("target_id", sa.String(length=36), nullable=False),
        sa.Column("challenge_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("challenge_hash"),
    )
    op.create_index("ix_operation_challenges_user_id", "operation_challenges", ["user_id"], unique=False)
    op.execute("""
        CREATE OR REPLACE FUNCTION finn_reject_ledger_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'ledger_entries are append-only';
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_ledger_entries_append_only
        BEFORE UPDATE OR DELETE ON ledger_entries
        FOR EACH ROW EXECUTE FUNCTION finn_reject_ledger_mutation();
    """)
    op.execute("""
        CREATE OR REPLACE FUNCTION finn_reject_audit_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'audit_log is append-only';
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_audit_log_append_only
        BEFORE UPDATE OR DELETE ON audit_log
        FOR EACH ROW EXECUTE FUNCTION finn_reject_audit_mutation();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_audit_log_append_only ON audit_log")
    op.execute("DROP TRIGGER IF EXISTS trg_ledger_entries_append_only ON ledger_entries")
    op.execute("DROP FUNCTION IF EXISTS finn_reject_audit_mutation()")
    op.execute("DROP FUNCTION IF EXISTS finn_reject_ledger_mutation()")
    Base.metadata.drop_all(bind=op.get_bind())
