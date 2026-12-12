"""add_inr_currency_and_pricing_tiers

Revision ID: b7f2d1e4c903
Revises: e9a1c4f2b805
Create Date: 2026-12-12 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7f2d1e4c903'
down_revision: Union[str, Sequence[str], None] = 'e9a1c4f2b805'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_INR_PLAN_PRICES = (
    ("free_trial", 0),
    ("solo", 49900),
    ("starter", 199900),
    ("institutional_pro", 599900),
    ("enterprise", 1999900),
)

_USD_PLAN_PRICES = (
    ("free_trial", 0),
    ("solo", 1900),
    ("starter", 4900),
    ("institutional_pro", 14900),
    ("enterprise", 49900),
)


def upgrade() -> None:
    """Add ISO 4217 currency column to subscription_plans and migrate default catalog tiers to INR paise."""
    with op.batch_alter_table('subscription_plans', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('currency', sa.String(length=3), nullable=False, server_default='INR')
        )

    plans_table = sa.table(
        'subscription_plans',
        sa.column('code', sa.String),
        sa.column('currency', sa.String),
        sa.column('price_monthly_cents', sa.Integer),
    )
    for code, minor_units in _INR_PLAN_PRICES:
        op.execute(
            plans_table.update()
            .where(plans_table.c.code == code)
            .values(currency='INR', price_monthly_cents=minor_units)
        )


def downgrade() -> None:
    """Restore previous USD pricing amounts and remove currency column."""
    plans_table = sa.table(
        'subscription_plans',
        sa.column('code', sa.String),
        sa.column('price_monthly_cents', sa.Integer),
    )
    for code, cents in _USD_PLAN_PRICES:
        op.execute(
            plans_table.update()
            .where(plans_table.c.code == code)
            .values(price_monthly_cents=cents)
        )

    with op.batch_alter_table('subscription_plans', schema=None) as batch_op:
        batch_op.drop_column('currency')
