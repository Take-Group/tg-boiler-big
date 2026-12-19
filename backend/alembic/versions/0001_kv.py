"""Tables of app.core.kv: key-value rows, sliding-window hits and HyperLogLog registers.

The window and HyperLogLog tables are UNLOGGED: no WAL, and a crash may empty them, which is fine for
rate limits and visitor counts.
"""

import sqlalchemy as sa
from alembic import op

revision = "0001_kv"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "kv",
        sa.Column("key", sa.Text(), primary_key=True),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_kv_expires_at", "kv", ["expires_at"])
    op.create_table(
        "kv_members",
        sa.Column("key", sa.Text(), primary_key=True),
        sa.Column("member", sa.Text(), primary_key=True),
        sa.Column("score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        prefixes=["UNLOGGED"],
    )
    op.create_index("ix_kv_members_expires_at", "kv_members", ["expires_at"])
    op.create_table(
        "kv_hll",
        sa.Column("key", sa.Text(), primary_key=True),
        sa.Column("register", sa.Integer(), primary_key=True),
        sa.Column("rank", sa.SmallInteger(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        prefixes=["UNLOGGED"],
    )
    op.create_index("ix_kv_hll_expires_at", "kv_hll", ["expires_at"])


def downgrade() -> None:
    op.drop_table("kv_hll")
    op.drop_table("kv_members")
    op.drop_table("kv")
