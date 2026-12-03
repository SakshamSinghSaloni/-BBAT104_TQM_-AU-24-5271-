"""add_nocase_collation_to_titles

Revision ID: c4fb143acc99
Revises: fdc637787403
Create Date: 2026-11-28 16:47:02.564398

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4fb143acc99'
down_revision: Union[str, Sequence[str], None] = 'fdc637787403'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    if op.get_bind().dialect.name == "sqlite":
        with op.batch_alter_table('quizzes', schema=None) as batch_op:
            batch_op.alter_column('title',
                   existing_type=sa.String(length=200),
                   type_=sa.String(length=200, collation='NOCASE'),
                   existing_nullable=False)

        with op.batch_alter_table('questions', schema=None) as batch_op:
            batch_op.alter_column('question_text',
                   existing_type=sa.Text(),
                   type_=sa.Text(collation='NOCASE'),
                   existing_nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    if op.get_bind().dialect.name == "sqlite":
        with op.batch_alter_table('questions', schema=None) as batch_op:
            batch_op.alter_column('question_text',
                   existing_type=sa.Text(collation='NOCASE'),
                   type_=sa.Text(),
                   existing_nullable=False)

        with op.batch_alter_table('quizzes', schema=None) as batch_op:
            batch_op.alter_column('title',
                   existing_type=sa.String(length=200, collation='NOCASE'),
                   type_=sa.String(length=200),
                   existing_nullable=False)
