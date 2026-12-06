"""Persist source CRM's step-based client dossier sections."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_client_section_records"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The baseline revision creates tables from current metadata. On a fresh
    # database this table is already present; older installations need it added.
    if inspect(op.get_bind()).has_table("client_section_records"):
        return
    op.create_table(
        "client_section_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("practice_id", sa.Integer(), sa.ForeignKey("practices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("client_id", sa.Integer(), sa.ForeignKey("clients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("section_key", sa.String(length=60), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="draft"),
        sa.Column("updated_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("client_id", "section_key", name="uq_client_section"),
    )
    op.create_index("ix_client_section_records_practice_id", "client_section_records", ["practice_id"])
    op.create_index("ix_client_section_records_client_id", "client_section_records", ["client_id"])


def downgrade() -> None:
    op.drop_index("ix_client_section_records_client_id", table_name="client_section_records")
    op.drop_index("ix_client_section_records_practice_id", table_name="client_section_records")
    op.drop_table("client_section_records")
