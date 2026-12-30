"""Appointment booking and database-level conflict prevention."""
from alembic import op
import sqlalchemy as sa
revision = '0004_appointments'
down_revision = '0003_hospital'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('appointments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('slot_id', sa.Integer(), sa.ForeignKey('doctor_slots.id'), nullable=True),
        sa.Column('patient_id', sa.Integer(), sa.ForeignKey('patient_profiles.id'), nullable=False),
        sa.Column('doctor_id', sa.Integer(), sa.ForeignKey('doctor_profiles.id'), nullable=False),
        sa.Column('starts_at', sa.DateTime(), nullable=False),
        sa.Column('active_start', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(24), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('slot_id'), sa.UniqueConstraint('patient_id','active_start'),
        mysql_engine='InnoDB', mysql_charset='utf8mb4', mysql_collate='utf8mb4_unicode_ci')

def downgrade():
    op.drop_table('appointments')
