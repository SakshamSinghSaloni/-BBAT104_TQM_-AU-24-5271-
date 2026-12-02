"""split_assessment_into_three_quiz_modes

Revision ID: e7a19c4d8b10
Revises: c4fb143acc99
Create Date: 2026-12-02 23:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e7a19c4d8b10'
down_revision: Union[str, Sequence[str], None] = 'c4fb143acc99'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Normalize legacy 'assessment' quiz mode rows and update default to 'class_test'."""
    op.execute(sa.text("UPDATE quizzes SET mode = 'class_test' WHERE mode = 'assessment' OR mode IS NULL"))
    with op.batch_alter_table('quizzes', schema=None) as batch_op:
        batch_op.alter_column(
            'mode',
            existing_type=sa.String(length=20),
            nullable=False,
            server_default='class_test',
        )


def downgrade() -> None:
    """Revert 'class_test' rows and column default back to 'assessment'."""
    with op.batch_alter_table('quizzes', schema=None) as batch_op:
        batch_op.alter_column(
            'mode',
            existing_type=sa.String(length=20),
            nullable=False,
            server_default='assessment',
        )
    op.execute(sa.text("UPDATE quizzes SET mode = 'assessment' WHERE mode = 'class_test'"))
