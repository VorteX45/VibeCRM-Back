"""Add active field to clients table

Revision ID: 005
Revises: 004
Create Date: 2026-12-21

"""
import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = '005'
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade():
    # Add active column to clients table
    op.add_column('clients', sa.Column('active', sa.Boolean(), nullable=False, server_default='1'))


def downgrade():
    # Remove column in reverse order
    op.drop_column('clients', 'active')
