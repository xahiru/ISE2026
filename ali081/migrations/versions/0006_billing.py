"""Invoices and simulated payments."""
from alembic import op
import sqlalchemy as sa
revision = '0006_billing'
down_revision = '0005_clinical'
branch_labels = None
depends_on = None


def stamps():
    return [sa.Column('created_at', sa.DateTime(), nullable=False), sa.Column('updated_at', sa.DateTime(), nullable=False)]


def upgrade():
    options = dict(mysql_engine='InnoDB', mysql_charset='utf8mb4', mysql_collate='utf8mb4_unicode_ci')
    op.create_table('invoices', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('consultation_id', sa.Integer(), sa.ForeignKey('consultations.id'), nullable=False, unique=True),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False), sa.Column('currency', sa.String(3), nullable=False), *stamps(), **options)
    op.create_table('payments', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('invoice_id', sa.Integer(), sa.ForeignKey('invoices.id'), nullable=False, unique=True),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('recorded_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False), *stamps(), **options)

    # Backfill consultations completed before Phase 6, including existing demo visits.
    op.execute(sa.text("""INSERT INTO invoices (consultation_id, amount, currency, created_at, updated_at)
        SELECT c.id, 100.00, 'CNY', c.created_at, c.updated_at FROM consultations c
        JOIN appointments a ON a.id = c.appointment_id WHERE a.status = 'completed'"""))


def downgrade():
    op.drop_table('payments')
    op.drop_table('invoices')
