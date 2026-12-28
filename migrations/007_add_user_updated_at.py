"""Add updated_at field to users table

Revision ID: 007_add_user_updated_at
Revises: 006_add_user_is_active
Create Date: 2026-12-28

"""
import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = '007_add_user_updated_at'
down_revision = '006_add_user_is_active'
branch_labels = None
depends_on = None


def upgrade():
    # Add updated_at column to users table
    op.add_column('users', sa.Column('updated_at', sa.DateTime(), nullable=True, server_default='now()'))

    # Backfill existing rows
    op.execute(sa.text("UPDATE users SET updated_at = now() WHERE updated_at IS NULL"))


def downgrade():
    # Remove column in reverse order
    op.drop_column('users', 'updated_at')
