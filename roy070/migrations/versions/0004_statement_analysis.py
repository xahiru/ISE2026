"""Add PostgreSQL storage for uploaded statement analysis."""

from alembic import op
import sqlalchemy as sa

revision = "0004_statement_analysis"
down_revision = "0003_transfer_policy"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "statement_imports",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("bill_code", sa.String(length=24), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("file_hash", sa.String(length=64), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("date_range_start", sa.Date(), nullable=True),
        sa.Column("date_range_end", sa.Date(), nullable=True),
        sa.Column("audit_metadata", sa.JSON(), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("row_count > 0", name="ck_statement_import_positive_rows"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "bill_code", name="uq_statement_import_user_code"),
        sa.UniqueConstraint("user_id", "file_hash", name="uq_statement_import_user_hash"),
    )
    op.create_index("ix_statement_imports_user_id", "statement_imports", ["user_id"], unique=False)
    op.create_index("ix_statement_imports_imported_at", "statement_imports", ["imported_at"], unique=False)

    op.create_table(
        "statement_transactions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("import_id", sa.String(length=36), nullable=False),
        sa.Column("source_row", sa.Integer(), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("amount", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False, server_default="Other"),
        sa.Column("is_recurring", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount <> 0", name="ck_statement_transaction_nonzero_amount"),
        sa.ForeignKeyConstraint(["import_id"], ["statement_imports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("import_id", "source_row", name="uq_statement_transaction_import_row"),
    )
    op.create_index("ix_statement_transactions_user_id", "statement_transactions", ["user_id"], unique=False)
    op.create_index("ix_statement_transactions_import_id", "statement_transactions", ["import_id"], unique=False)
    op.create_index(
        "ix_statement_transaction_user_date",
        "statement_transactions",
        ["user_id", "transaction_date"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_statement_transaction_user_date", table_name="statement_transactions")
    op.drop_index("ix_statement_transactions_import_id", table_name="statement_transactions")
    op.drop_index("ix_statement_transactions_user_id", table_name="statement_transactions")
    op.drop_table("statement_transactions")
    op.drop_index("ix_statement_imports_imported_at", table_name="statement_imports")
    op.drop_index("ix_statement_imports_user_id", table_name="statement_imports")
    op.drop_table("statement_imports")
