"""add_multi_institutional_tenancy_and_rbac

Revision ID: f3b8c9e21a04
Revises: e7a19c4d8b10
Create Date: 2026-12-03 19:30:00.000000

"""
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f3b8c9e21a04'
down_revision: Union[str, Sequence[str], None] = 'e7a19c4d8b10'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create institutions, memberships, invites, platform_role, and tenant-scoped quizzes."""
    op.create_table(
        'institutions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('canonical_name', sa.String(length=200), nullable=False),
        sa.Column('slug', sa.String(length=120), nullable=False),
        sa.Column('official_domain', sa.String(length=255), nullable=True),
        sa.Column('inst_type', sa.String(length=30), nullable=False),
        sa.Column('join_code', sa.String(length=32), nullable=True),
        sa.Column('verification_status', sa.String(length=30), nullable=False, server_default='pending'),
        sa.Column('created_at', sa.String(length=50), nullable=False),
        sa.Column('updated_at', sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('institutions', schema=None) as batch_op:
        batch_op.create_index('ix_institutions_canonical_name', ['canonical_name'], unique=True)
        batch_op.create_index('ix_institutions_slug', ['slug'], unique=True)
        batch_op.create_index('ix_institutions_official_domain', ['official_domain'], unique=True)
        batch_op.create_index('ix_institutions_join_code', ['join_code'], unique=True)

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('platform_role', sa.String(length=20), nullable=False, server_default='user')
        )

    op.create_table(
        'institution_memberships',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('institution_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=30), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('invited_by_user_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.String(length=50), nullable=False),
        sa.Column('updated_at', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['invited_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'institution_id', name='uq_user_institution_membership'),
    )
    with op.batch_alter_table('institution_memberships', schema=None) as batch_op:
        batch_op.create_index('ix_institution_memberships_user_id', ['user_id'], unique=False)
        batch_op.create_index('ix_institution_memberships_institution_id', ['institution_id'], unique=False)

    op.create_table(
        'institution_invites',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('institution_id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('intended_role', sa.String(length=30), nullable=False),
        sa.Column('token_hash', sa.String(length=128), nullable=False),
        sa.Column('invited_by_user_id', sa.Integer(), nullable=True),
        sa.Column('expires_at', sa.String(length=50), nullable=False),
        sa.Column('accepted_at', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['invited_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('institution_id', 'email', name='uq_institution_invite_email'),
    )
    with op.batch_alter_table('institution_invites', schema=None) as batch_op:
        batch_op.create_index('ix_institution_invites_institution_id', ['institution_id'], unique=False)
        batch_op.create_index('ix_institution_invites_email', ['email'], unique=False)
        batch_op.create_index('ix_institution_invites_token_hash', ['token_hash'], unique=True)

    with op.batch_alter_table('quizzes', schema=None) as batch_op:
        batch_op.drop_index('ix_quizzes_title')
        batch_op.add_column(sa.Column('institution_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            'fk_quizzes_institution_id_institutions',
            'institutions',
            ['institution_id'],
            ['id'],
            ondelete='CASCADE',
        )
        batch_op.create_index('ix_quizzes_institution_id', ['institution_id'], unique=False)
        batch_op.create_index('ix_quizzes_title', ['title'], unique=False)
        batch_op.create_unique_constraint('uq_institution_quiz_title', ['institution_id', 'title'])
        batch_op.create_index(
            'uq_unscoped_quiz_title',
            ['title'],
            unique=True,
            sqlite_where=sa.text('institution_id IS NULL'),
            postgresql_where=sa.text('institution_id IS NULL'),
        )

    # Backfill existing users into 1-seat Solo Educator tenants and attach existing quizzes cleanly
    if not context.is_offline_mode():
        conn = op.get_bind()
        now = datetime.now(timezone.utc).isoformat()
        users = conn.execute(sa.text("SELECT id, email, name FROM users ORDER BY id ASC")).fetchall()
        user_to_inst = {}
        for user_id, email, name in users:
            canonical = f"solo:{email.strip().lower()}"
            slug = f"solo-{user_id}"
            display_name = f"{name.strip()} (Solo)"
            conn.execute(
                sa.text(
                    "INSERT INTO institutions "
                    "(name, canonical_name, slug, official_domain, inst_type, join_code, verification_status, created_at, updated_at) "
                    "VALUES (:name, :canonical, :slug, NULL, 'solo', NULL, 'verified', :now, :now)"
                ),
                {"name": display_name, "canonical": canonical, "slug": slug, "now": now},
            )
            inst_id = conn.execute(
                sa.text("SELECT id FROM institutions WHERE canonical_name = :canonical"),
                {"canonical": canonical},
            ).scalar_one()
            conn.execute(
                sa.text(
                    "INSERT INTO institution_memberships "
                    "(user_id, institution_id, role, status, invited_by_user_id, created_at, updated_at) "
                    "VALUES (:uid, :iid, 'institution_admin', 'active', NULL, :now, :now)"
                ),
                {"uid": user_id, "iid": inst_id, "now": now},
            )
            user_to_inst[user_id] = inst_id

        for user_id, inst_id in user_to_inst.items():
            conn.execute(
                sa.text("UPDATE quizzes SET institution_id = :iid WHERE creator_id = :uid AND institution_id IS NULL"),
                {"iid": inst_id, "uid": user_id},
            )


def downgrade() -> None:
    """Revert tenant-scoped quizzes, invites, memberships, platform_role, and institutions."""
    with op.batch_alter_table('quizzes', schema=None) as batch_op:
        batch_op.drop_index('uq_unscoped_quiz_title')
        batch_op.drop_constraint('uq_institution_quiz_title', type_='unique')
        batch_op.drop_index('ix_quizzes_title')
        batch_op.drop_index('ix_quizzes_institution_id')
        batch_op.drop_constraint('fk_quizzes_institution_id_institutions', type_='foreignkey')
        batch_op.drop_column('institution_id')
        batch_op.create_index('ix_quizzes_title', ['title'], unique=True)

    with op.batch_alter_table('institution_invites', schema=None) as batch_op:
        batch_op.drop_index('ix_institution_invites_token_hash')
        batch_op.drop_index('ix_institution_invites_email')
        batch_op.drop_index('ix_institution_invites_institution_id')
    op.drop_table('institution_invites')

    with op.batch_alter_table('institution_memberships', schema=None) as batch_op:
        batch_op.drop_index('ix_institution_memberships_institution_id')
        batch_op.drop_index('ix_institution_memberships_user_id')
    op.drop_table('institution_memberships')

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('platform_role')

    with op.batch_alter_table('institutions', schema=None) as batch_op:
        batch_op.drop_index('ix_institutions_join_code')
        batch_op.drop_index('ix_institutions_official_domain')
        batch_op.drop_index('ix_institutions_slug')
        batch_op.drop_index('ix_institutions_canonical_name')
    op.drop_table('institutions')
