"""add created_at

Revision ID: 28f5fb424c9b
Revises: 
Create Date: 2026-02-22 19:48:13.266954

"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '28f5fb424c9b'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # Add created_at column
    op.add_column(
        'documents',
        sa.Column('created_at', sa.DateTime(), nullable=True)
    )

    # Add updated_at column
    op.add_column(
        'documents',
        sa.Column('updated_at', sa.DateTime(), nullable=True)
    )


def downgrade() -> None:
    """Downgrade schema."""

    # Remove updated_at column
    op.drop_column('documents', 'updated_at')

    # Remove created_at column
    op.drop_column('documents', 'created_at')
