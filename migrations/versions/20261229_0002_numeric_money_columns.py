"""migrate money columns from Float to Numeric(12, 2)

Revision ID: 20261229_0002
Revises: 20261224_0001
Create Date: 2026-12-29 09:50:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20261229_0002"
down_revision = "20261224_0001"
branch_labels = None
depends_on = None


MONEY_COLUMN_SPECS = (
    (
        "user",
        (
            ("daily_budget", True),
            ("wishlist_price", True),
        ),
    ),
    (
        "menu",
        (
            ("price", False),
        ),
    ),
    (
        "expense",
        (
            ("price", False),
        ),
    ),
    (
        "online_order",
        (
            ("price", False),
            ("shipping_cost", False),
        ),
    ),
    (
        "monthly_budget",
        (
            ("monthly_income", False),
            ("fixed_internet", False),
            ("fixed_phone", False),
            ("fixed_water", False),
            ("fixed_electric", False),
            ("fixed_rent", False),
            ("fixed_other", False),
        ),
    ),
)


def _alter_money_columns(*, to_numeric: bool) -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    for table_name, columns in MONEY_COLUMN_SPECS:
        if table_name not in existing_tables:
            continue
        existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
        target_cols = [(col_name, nullable) for col_name, nullable in columns if col_name in existing_cols]
        if not target_cols:
            continue

        with op.batch_alter_table(table_name) as batch_op:
            for col_name, nullable in target_cols:
                if to_numeric:
                    batch_op.alter_column(
                        col_name,
                        existing_type=sa.Float(),
                        type_=sa.Numeric(precision=12, scale=2),
                        existing_nullable=nullable,
                    )
                else:
                    batch_op.alter_column(
                        col_name,
                        existing_type=sa.Numeric(precision=12, scale=2),
                        type_=sa.Float(),
                        existing_nullable=nullable,
                    )


def upgrade():
    _alter_money_columns(to_numeric=True)


def downgrade():
    _alter_money_columns(to_numeric=False)
