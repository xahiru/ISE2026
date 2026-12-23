"""Hospital directory and availability."""
from alembic import op
import sqlalchemy as sa
revision = '0003_hospital'
down_revision = '0002_seed_roles'
branch_labels = None
depends_on = None
MYSQL = dict(mysql_engine='InnoDB', mysql_charset='utf8mb4', mysql_collate='utf8mb4_unicode_ci')


def timestamps():
    return [sa.Column('created_at', sa.DateTime(), nullable=False), sa.Column('updated_at', sa.DateTime(), nullable=False)]


def upgrade():
    op.create_table('departments', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('name', sa.String(100), nullable=False, unique=True), sa.Column('description', sa.String(255), nullable=False), *timestamps(), **MYSQL)
    op.create_table('doctor_profiles', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False, unique=True), sa.Column('department_id', sa.Integer(), sa.ForeignKey('departments.id'), nullable=False), sa.Column('specialty', sa.String(100), nullable=False), *timestamps(), **MYSQL)
    op.create_index('ix_doctor_profiles_department_id', 'doctor_profiles', ['department_id'])
    op.create_table('patient_profiles', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True, unique=True), sa.Column('full_name', sa.String(100), nullable=False), sa.Column('phone', sa.String(40), nullable=False), *timestamps(), **MYSQL)
    op.create_table('doctor_slots', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('doctor_id', sa.Integer(), sa.ForeignKey('doctor_profiles.id'), nullable=False), sa.Column('starts_at', sa.DateTime(), nullable=False), sa.UniqueConstraint('doctor_id','starts_at'), *timestamps(), **MYSQL)


def downgrade():
    for table in ('doctor_slots','patient_profiles','doctor_profiles','departments'):
        op.drop_table(table)
