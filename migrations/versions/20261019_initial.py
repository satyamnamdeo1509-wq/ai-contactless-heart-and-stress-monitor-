"""Initial schema baseline.

Revision ID: 20261019_initial
Revises:
Create Date: 2026-10-19
"""
from alembic import op
from heart_platform.db.models import Base

revision = '20261019_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Initial baseline only; subsequent schema modifications must use explicit op.add_column, etc.
    Base.metadata.create_all(bind=op.get_bind())


def downgrade():
    # Destructive. Only run in development after backup.
    Base.metadata.drop_all(bind=op.get_bind())
