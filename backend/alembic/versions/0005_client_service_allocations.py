"""Add normalized client service assignments and staff allocation."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0005_client_service_allocations"
down_revision = "0004_local_mailbox"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if inspect(op.get_bind()).has_table("client_service_allocations"):
        return
    op.create_table(
        "client_service_allocations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("practice_id", sa.Integer(), sa.ForeignKey("practices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("client_id", sa.Integer(), sa.ForeignKey("clients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("service_id", sa.Integer(), sa.ForeignKey("services.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assigned_staff_id", sa.Integer(), sa.ForeignKey("staff_details.id", ondelete="SET NULL"), nullable=True),
        sa.Column("fee", sa.Float(), nullable=False, server_default="0"),
        sa.Column("frequency", sa.String(30), nullable=False, server_default="annual"),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("target_days", sa.Integer(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("client_id", "service_id", name="uq_client_service_allocation"),
    )
    op.create_index("ix_client_service_allocations_practice_id", "client_service_allocations", ["practice_id"])
    op.create_index("ix_client_service_allocations_client_id", "client_service_allocations", ["client_id"])
    op.create_index("ix_client_service_allocations_service_id", "client_service_allocations", ["service_id"])
    op.create_index("ix_client_service_allocations_assigned_staff_id", "client_service_allocations", ["assigned_staff_id"])


def downgrade() -> None:
    if inspect(op.get_bind()).has_table("client_service_allocations"):
        for name in ("assigned_staff_id", "service_id", "client_id", "practice_id"):
            op.drop_index(f"ix_client_service_allocations_{name}", table_name="client_service_allocations")
        op.drop_table("client_service_allocations")
