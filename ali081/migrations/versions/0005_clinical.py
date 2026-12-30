"""Consultations and prescription records."""
from alembic import op
import sqlalchemy as sa
revision = '0005_clinical'
down_revision = '0004_appointments'
branch_labels = None
depends_on = None


def stamps():
    return [sa.Column('created_at', sa.DateTime(), nullable=False), sa.Column('updated_at', sa.DateTime(), nullable=False)]


def upgrade():
    options = dict(mysql_engine='InnoDB', mysql_charset='utf8mb4', mysql_collate='utf8mb4_unicode_ci')
    op.create_table('consultations', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('appointment_id', sa.Integer(), sa.ForeignKey('appointments.id'), nullable=False, unique=True),
        sa.Column('symptoms', sa.Text(), nullable=False), sa.Column('diagnosis', sa.Text(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=False), *stamps(), **options)
    op.create_table('prescriptions', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('consultation_id', sa.Integer(), sa.ForeignKey('consultations.id'), nullable=False),
        sa.Column('medication', sa.String(160), nullable=False), sa.Column('instructions', sa.String(500), nullable=False),
        *stamps(), **options)
    op.create_index(op.f('ix_prescriptions_consultation_id'), 'prescriptions', ['consultation_id'])


def downgrade():
    op.drop_table('prescriptions')
    op.drop_table('consultations')
