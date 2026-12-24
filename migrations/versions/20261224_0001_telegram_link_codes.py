"""add telegram_link_codes table

Revision ID: 20261224_0001
Revises:
Create Date: 2026-12-24 07:05:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20261224_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "telegram_link_codes" not in existing_tables:
        op.create_table(
            "telegram_link_codes",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("code", sa.String(length=16), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_telegram_link_codes_user_id", "telegram_link_codes", ["user_id"], unique=False)
        op.create_index("ix_telegram_link_codes_code", "telegram_link_codes", ["code"], unique=True)


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "telegram_link_codes" in existing_tables:
        op.drop_index("ix_telegram_link_codes_code", table_name="telegram_link_codes")
        op.drop_index("ix_telegram_link_codes_user_id", table_name="telegram_link_codes")
        op.drop_table("telegram_link_codes")
