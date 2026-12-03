"""add_proctor_events_and_pg_parity

Revision ID: e9a1c4f2b805
Revises: d4e7f1b8c302
Create Date: 2026-12-03 20:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e9a1c4f2b805'
down_revision: Union[str, Sequence[str], None] = 'd4e7f1b8c302'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add proctor_events, participant time_extension_minutes, and dialect-portable functional unique indexes."""
    with op.batch_alter_table('participants', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('time_extension_minutes', sa.Integer(), nullable=False, server_default='0')
        )

    # Remove SQLite-only NOCASE collation safely on SQLite and standardize on lower() unique indexes
    if op.get_bind().dialect.name == 'sqlite':
        with op.batch_alter_table('quizzes', schema=None) as batch_op:
            batch_op.alter_column(
                'title',
                existing_type=sa.String(length=200, collation='NOCASE'),
                type_=sa.String(length=200),
                existing_nullable=False,
            )
        with op.batch_alter_table('questions', schema=None) as batch_op:
            batch_op.alter_column(
                'question_text',
                existing_type=sa.Text(collation='NOCASE'),
                type_=sa.Text(),
                existing_nullable=False,
            )

    op.create_index(
        'uq_institution_quiz_title_ci',
        'quizzes',
        ['institution_id', sa.text('lower(title)')],
        unique=True,
        sqlite_where=sa.text('institution_id IS NOT NULL'),
        postgresql_where=sa.text('institution_id IS NOT NULL'),
    )
    op.create_index(
        'uq_unscoped_quiz_title_ci',
        'quizzes',
        [sa.text('lower(title)')],
        unique=True,
        sqlite_where=sa.text('institution_id IS NULL'),
        postgresql_where=sa.text('institution_id IS NULL'),
    )
    op.create_index(
        'uq_quiz_question_text_ci',
        'questions',
        ['quiz_id', sa.text('lower(question_text)')],
        unique=True,
    )

    op.create_table(
        'proctor_events',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('participant_id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(length=40), nullable=False),
        sa.Column('details_json', sa.Text(), nullable=True),
        sa.Column('occurred_at', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['participant_id'], ['participants.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('proctor_events', schema=None) as batch_op:
        batch_op.create_index('ix_proctor_events_session_id', ['session_id'], unique=False)
        batch_op.create_index('ix_proctor_events_participant_id', ['participant_id'], unique=False)
        batch_op.create_index('ix_proctor_events_event_type', ['event_type'], unique=False)
        batch_op.create_index('ix_proctor_events_occurred_at', ['occurred_at'], unique=False)


def downgrade() -> None:
    """Drop proctor_events, functional indexes, and participant time_extension_minutes."""
    with op.batch_alter_table('proctor_events', schema=None) as batch_op:
        batch_op.drop_index('ix_proctor_events_occurred_at')
        batch_op.drop_index('ix_proctor_events_event_type')
        batch_op.drop_index('ix_proctor_events_participant_id')
        batch_op.drop_index('ix_proctor_events_session_id')
    op.drop_table('proctor_events')

    op.drop_index('uq_quiz_question_text_ci', table_name='questions')
    op.drop_index('uq_unscoped_quiz_title_ci', table_name='quizzes')
    op.drop_index('uq_institution_quiz_title_ci', table_name='quizzes')

    if op.get_bind().dialect.name == 'sqlite':
        with op.batch_alter_table('questions', schema=None) as batch_op:
            batch_op.alter_column(
                'question_text',
                existing_type=sa.Text(),
                type_=sa.Text(collation='NOCASE'),
                existing_nullable=False,
            )
        with op.batch_alter_table('quizzes', schema=None) as batch_op:
            batch_op.alter_column(
                'title',
                existing_type=sa.String(length=200),
                type_=sa.String(length=200, collation='NOCASE'),
                existing_nullable=False,
            )

    with op.batch_alter_table('participants', schema=None) as batch_op:
        batch_op.drop_column('time_extension_minutes')
