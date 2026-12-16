"""add_question_accepted_answers

Revision ID: d8a4c2f9e107
Revises: b7f2d1e4c903
Create Date: 2026-12-16 20:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd8a4c2f9e107'
down_revision: Union[str, Sequence[str], None] = 'b7f2d1e4c903'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add nullable accepted_answers_json column on questions for multi-key short_answer grading."""
    with op.batch_alter_table('questions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('accepted_answers_json', sa.Text(), nullable=True))


def downgrade() -> None:
    """Remove accepted_answers_json column from questions."""
    with op.batch_alter_table('questions', schema=None) as batch_op:
        batch_op.drop_column('accepted_answers_json')
