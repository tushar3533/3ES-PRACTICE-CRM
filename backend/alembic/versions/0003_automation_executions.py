"""Persist idempotent local reminder execution records."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0003_automation_executions"
down_revision = "0002_client_section_records"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if inspect(op.get_bind()).has_table("automation_executions"):
        return
    op.create_table(
        "automation_executions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("practice_id", sa.Integer(), sa.ForeignKey("practices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rule_key", sa.String(120), nullable=False),
        sa.Column("entity_type", sa.String(60), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("run_date", sa.Date(), nullable=False),
        sa.Column("notification_id", sa.Integer(), sa.ForeignKey("notification.id", ondelete="SET NULL"), nullable=True),
        sa.Column("result", sa.String(30), nullable=False, server_default="created"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("practice_id", "rule_key", "entity_type", "entity_id", "user_id", "run_date", name="uq_automation_execution"),
    )
    op.create_index("ix_automation_executions_practice_id", "automation_executions", ["practice_id"])


def downgrade() -> None:
    if inspect(op.get_bind()).has_table("automation_executions"):
        op.drop_index("ix_automation_executions_practice_id", table_name="automation_executions")
        op.drop_table("automation_executions")
