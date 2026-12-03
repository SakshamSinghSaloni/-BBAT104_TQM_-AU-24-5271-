"""add_cbt_runner_and_responses

Revision ID: d4e7f1b8c302
Revises: c1f8a3d5b209
Create Date: 2026-12-03 20:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd4e7f1b8c302'
down_revision: Union[str, Sequence[str], None] = 'c1f8a3d5b209'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Extend participants for CBT deadlines/status, allow fractional negative marks on submissions, and create cbt_responses."""
    with op.batch_alter_table('participants', schema=None) as batch_op:
        batch_op.add_column(sa.Column('user_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('server_deadline_utc', sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column('last_heartbeat_at', sa.String(length=50), nullable=True))
        batch_op.add_column(
            sa.Column('attempt_status', sa.String(length=30), nullable=False, server_default='active')
        )
        batch_op.create_index('ix_participants_user_id', ['user_id'], unique=False)
        batch_op.create_foreign_key(
            'fk_participants_user_id', 'users', ['user_id'], ['id'], ondelete='SET NULL'
        )

    with op.batch_alter_table('submissions', schema=None) as batch_op:
        batch_op.alter_column(
            'points_awarded',
            existing_type=sa.Integer(),
            type_=sa.Float(),
            existing_nullable=False,
        )

    op.create_table(
        'cbt_responses',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('participant_id', sa.Integer(), nullable=False),
        sa.Column('question_id', sa.Integer(), nullable=False),
        sa.Column('selected_answer', sa.Text(), nullable=True),
        sa.Column('palette_state', sa.String(length=30), nullable=False, server_default='not_visited'),
        sa.Column('time_spent_sec', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('updated_at', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['participant_id'], ['participants.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['question_id'], ['questions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('participant_id', 'question_id', name='uq_cbt_participant_question'),
    )
    with op.batch_alter_table('cbt_responses', schema=None) as batch_op:
        batch_op.create_index('ix_cbt_responses_participant_id', ['participant_id'], unique=False)
        batch_op.create_index('ix_cbt_responses_question_id', ['question_id'], unique=False)


def downgrade() -> None:
    """Drop cbt_responses, revert submissions.points_awarded to Integer, and drop CBT columns on participants."""
    with op.batch_alter_table('cbt_responses', schema=None) as batch_op:
        batch_op.drop_index('ix_cbt_responses_question_id')
        batch_op.drop_index('ix_cbt_responses_participant_id')
    op.drop_table('cbt_responses')

    with op.batch_alter_table('submissions', schema=None) as batch_op:
        batch_op.alter_column(
            'points_awarded',
            existing_type=sa.Float(),
            type_=sa.Integer(),
            existing_nullable=False,
        )

    with op.batch_alter_table('participants', schema=None) as batch_op:
        batch_op.drop_constraint('fk_participants_user_id', type_='foreignkey')
        batch_op.drop_index('ix_participants_user_id')
        batch_op.drop_column('attempt_status')
        batch_op.drop_column('last_heartbeat_at')
        batch_op.drop_column('server_deadline_utc')
        batch_op.drop_column('user_id')
