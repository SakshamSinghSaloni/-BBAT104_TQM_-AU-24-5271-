"""add_subscriptions_quotas_and_audit_logs

Revision ID: a9d4e2f7c801
Revises: f3b8c9e21a04
Create Date: 2026-12-03 19:50:00.000000

"""
from datetime import datetime, timedelta, timezone
from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a9d4e2f7c801'
down_revision: Union[str, Sequence[str], None] = 'f3b8c9e21a04'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_DEFAULT_PLANS = [
    ("free_trial", "Free Trial", 0, 3, 25, 50, False, False),
    ("solo", "Solo Educator", 1900, 1, 25, 50, False, False),
    ("starter", "Starter Institution", 4900, 10, 100, 200, False, False),
    ("institutional_pro", "Institutional Pro", 14900, 50, 500, 1000, True, True),
    ("enterprise", "Enterprise Exam Board", 49900, 500, 5000, 10000, True, True),
]


def upgrade() -> None:
    """Create subscription_plans, subscriptions, audit_logs, seed defaults, and backfill existing tenants."""
    op.create_table(
        'subscription_plans',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('code', sa.String(length=40), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('price_monthly_cents', sa.Integer(), nullable=False),
        sa.Column('max_instructors', sa.Integer(), nullable=False),
        sa.Column('max_quizzes', sa.Integer(), nullable=False),
        sa.Column('max_concurrent_candidates', sa.Integer(), nullable=False),
        sa.Column('allow_cbt_mode', sa.Boolean(), nullable=False),
        sa.Column('allow_proctoring', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('subscription_plans', schema=None) as batch_op:
        batch_op.create_index('ix_subscription_plans_code', ['code'], unique=True)

    op.create_table(
        'subscriptions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('institution_id', sa.Integer(), nullable=False),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('starts_at', sa.String(length=50), nullable=False),
        sa.Column('ends_at', sa.String(length=50), nullable=True),
        sa.Column('external_billing_ref', sa.String(length=120), nullable=True),
        sa.Column('updated_at', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['plan_id'], ['subscription_plans.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('subscriptions', schema=None) as batch_op:
        batch_op.create_index('ix_subscriptions_institution_id', ['institution_id'], unique=True)
        batch_op.create_index('ix_subscriptions_plan_id', ['plan_id'], unique=False)

    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('actor_user_id', sa.Integer(), nullable=True),
        sa.Column('institution_id', sa.Integer(), nullable=True),
        sa.Column('action', sa.String(length=80), nullable=False),
        sa.Column('target_type', sa.String(length=50), nullable=False),
        sa.Column('target_id', sa.String(length=80), nullable=True),
        sa.Column('idempotency_key', sa.String(length=120), nullable=True),
        sa.Column('details_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('audit_logs', schema=None) as batch_op:
        batch_op.create_index('ix_audit_logs_actor_user_id', ['actor_user_id'], unique=False)
        batch_op.create_index('ix_audit_logs_institution_id', ['institution_id'], unique=False)
        batch_op.create_index('ix_audit_logs_action', ['action'], unique=False)
        batch_op.create_index('ix_audit_logs_idempotency_key', ['idempotency_key'], unique=True)

    # Seed default commercial plan catalog & attach existing institutions to default plans
    if not context.is_offline_mode():
        conn = op.get_bind()
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat()
        trial_end = (now_dt + timedelta(days=14)).isoformat()

        plan_ids = {}
        for code, name, price, max_inst, max_q, max_cand, allow_cbt, allow_proc in _DEFAULT_PLANS:
            conn.execute(
                sa.text(
                    "INSERT INTO subscription_plans "
                    "(code, name, price_monthly_cents, max_instructors, max_quizzes, max_concurrent_candidates, allow_cbt_mode, allow_proctoring, created_at) "
                    "VALUES (:code, :name, :price, :max_inst, :max_q, :max_cand, :allow_cbt, :allow_proc, :now)"
                ),
                {
                    "code": code,
                    "name": name,
                    "price": price,
                    "max_inst": max_inst,
                    "max_q": max_q,
                    "max_cand": max_cand,
                    "allow_cbt": allow_cbt,
                    "allow_proc": allow_proc,
                    "now": now,
                },
            )
            plan_ids[code] = conn.execute(
                sa.text("SELECT id FROM subscription_plans WHERE code = :code"),
                {"code": code},
            ).scalar_one()

        existing_orgs = conn.execute(sa.text("SELECT id, inst_type FROM institutions ORDER BY id ASC")).fetchall()
        for inst_id, inst_type in existing_orgs:
            code = "solo" if inst_type == "solo" else "free_trial"
            sub_status = "active" if inst_type == "solo" else "trialing"
            ends_at = None if inst_type == "solo" else trial_end
            conn.execute(
                sa.text(
                    "INSERT INTO subscriptions (institution_id, plan_id, status, starts_at, ends_at, external_billing_ref, updated_at) "
                    "VALUES (:iid, :pid, :status, :starts_at, :ends_at, NULL, :updated_at)"
                ),
                {
                    "iid": inst_id,
                    "pid": plan_ids[code],
                    "status": sub_status,
                    "starts_at": now,
                    "ends_at": ends_at,
                    "updated_at": now,
                },
            )


def downgrade() -> None:
    """Drop audit_logs, subscriptions, and subscription_plans."""
    with op.batch_alter_table('audit_logs', schema=None) as batch_op:
        batch_op.drop_index('ix_audit_logs_idempotency_key')
        batch_op.drop_index('ix_audit_logs_action')
        batch_op.drop_index('ix_audit_logs_institution_id')
        batch_op.drop_index('ix_audit_logs_actor_user_id')
    op.drop_table('audit_logs')

    with op.batch_alter_table('subscriptions', schema=None) as batch_op:
        batch_op.drop_index('ix_subscriptions_plan_id')
        batch_op.drop_index('ix_subscriptions_institution_id')
    op.drop_table('subscriptions')

    with op.batch_alter_table('subscription_plans', schema=None) as batch_op:
        batch_op.drop_index('ix_subscription_plans_code')
    op.drop_table('subscription_plans')
