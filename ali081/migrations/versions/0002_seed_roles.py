"""Seed the four approved account roles; preserve existing role IDs."""
from alembic import op
import sqlalchemy as sa

revision = '0002_seed_roles'
down_revision = '0001_foundation'
branch_labels = None
depends_on = None


def upgrade():
    roles = sa.table('roles', sa.column('name', sa.String), sa.column('description', sa.String))
    conn = op.get_bind()
    existing = set(conn.execute(sa.select(roles.c.name)).scalars())
    for name in ('patient', 'doctor', 'receptionist', 'administrator'):
        if name not in existing:
            conn.execute(roles.insert().values(name=name, description=name.title()))


def downgrade():
    # Phase 1 supports these rows too; retain them to preserve user references.
    # Downgrading all the way to base removes the tables via 0001.
    pass
