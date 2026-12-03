"""add_cbt_exam_configs_and_registrations

Revision ID: c1f8a3d5b209
Revises: a9d4e2f7c801
Create Date: 2026-12-03 20:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c1f8a3d5b209'
down_revision: Union[str, Sequence[str], None] = 'a9d4e2f7c801'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create cbt_exam_configs and cbt_registrations tables with composite Q06 unique constraints."""
    op.create_table(
        'cbt_exam_configs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('scheduled_start_utc', sa.String(length=50), nullable=False),
        sa.Column('scheduled_end_utc', sa.String(length=50), nullable=False),
        sa.Column('duration_minutes', sa.Integer(), nullable=False),
        sa.Column('late_join_cutoff_minutes', sa.Integer(), nullable=False),
        sa.Column('negative_marking_ratio', sa.Float(), nullable=False),
        sa.Column('paper_locked', sa.Boolean(), nullable=False),
        sa.Column('open_registration_enabled', sa.Boolean(), nullable=False),
        sa.Column('results_published', sa.Boolean(), nullable=False),
        sa.Column('approved_by_controller_id', sa.Integer(), nullable=True),
        sa.Column('published_at', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.String(length=50), nullable=False),
        sa.Column('updated_at', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['approved_by_controller_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('cbt_exam_configs', schema=None) as batch_op:
        batch_op.create_index('ix_cbt_exam_configs_session_id', ['session_id'], unique=True)

    op.create_table(
        'cbt_registrations',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('institution_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('roll_number', sa.String(length=100), nullable=False),
        sa.Column('admit_code', sa.String(length=40), nullable=False),
        sa.Column('eligibility_status', sa.String(length=30), nullable=False),
        sa.Column('created_at', sa.String(length=50), nullable=False),
        sa.Column('updated_at', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('session_id', 'roll_number', name='uq_cbt_session_roll'),
        sa.UniqueConstraint('session_id', 'user_id', name='uq_cbt_session_user'),
    )
    with op.batch_alter_table('cbt_registrations', schema=None) as batch_op:
        batch_op.create_index('ix_cbt_registrations_session_id', ['session_id'], unique=False)
        batch_op.create_index('ix_cbt_registrations_institution_id', ['institution_id'], unique=False)
        batch_op.create_index('ix_cbt_registrations_user_id', ['user_id'], unique=False)
        batch_op.create_index('ix_cbt_registrations_admit_code', ['admit_code'], unique=True)


def downgrade() -> None:
    """Drop cbt_registrations and cbt_exam_configs."""
    with op.batch_alter_table('cbt_registrations', schema=None) as batch_op:
        batch_op.drop_index('ix_cbt_registrations_admit_code')
        batch_op.drop_index('ix_cbt_registrations_user_id')
        batch_op.drop_index('ix_cbt_registrations_institution_id')
        batch_op.drop_index('ix_cbt_registrations_session_id')
    op.drop_table('cbt_registrations')

    with op.batch_alter_table('cbt_exam_configs', schema=None) as batch_op:
        batch_op.drop_index('ix_cbt_exam_configs_session_id')
    op.drop_table('cbt_exam_configs')
