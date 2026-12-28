"""Add is_active field to users table

Revision ID: 006_add_user_is_active
Revises: 005_add_active_field
Create Date: 2026-12-27

"""
import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = '006_add_user_is_active'
down_revision = '005_add_active_field'
branch_labels = None
depends_on = None


def upgrade():
    # Add is_active column to users table
    op.add_column('users', sa.Column('is_active', sa.Boolean(), nullable=False, server_default='1'))


def downgrade():
    # Remove column in reverse order
    op.drop_column('users', 'is_active')
