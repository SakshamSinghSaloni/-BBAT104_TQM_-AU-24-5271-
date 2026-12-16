"""add_question_topic

Revision ID: f4a9c2e81b15
Revises: d8a4c2f9e107
Create Date: 2026-12-16 20:32:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f4a9c2e81b15'
down_revision: Union[str, Sequence[str], None] = 'd8a4c2f9e107'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add nullable topic column on questions for diagnostic grouping."""
    with op.batch_alter_table('questions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('topic', sa.String(length=100), nullable=True))


def downgrade() -> None:
    """Remove topic column from questions."""
    with op.batch_alter_table('questions', schema=None) as batch_op:
        batch_op.drop_column('topic')
