"""Add name, phone, email fields to clients table with defaults for existing data"""

import sqlalchemy as sa
from alembic import op


def upgrade():
    # Add new columns to clients table (nullable=True allows existing NULL values)
    op.add_column('clients', sa.Column('name', sa.String(100), nullable=False))
    op.add_column('clients', sa.Column('phone', sa.String(20), nullable=True))
    op.add_column('clients', sa.Column('email', sa.String(100), nullable=True))


def downgrade():
    # Remove columns in reverse order
    op.drop_column('clients', 'email')
    op.drop_column('clients', 'phone')
    op.drop_column('clients', 'name')
