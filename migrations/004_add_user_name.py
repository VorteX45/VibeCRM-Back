"""Add name field to User model

Revision ID: 004_add_user_name
Revises: 003_add_client_fields
Create Date: 2025-12-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '004_add_user_name'
down_revision: Union[str, None] = '003_add_client_fields'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add name column to users table
    op.add_column('users', sa.Column('name', sa.String(100), nullable=True))


def downgrade() -> None:
    # Remove name column from users table
    op.drop_column('users', 'name')
