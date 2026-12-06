"""Store reusable workflow steps and checklist templates."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0007_workflow_blueprint_tasks"
down_revision = "0006_recurring_task_instances"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if inspect(op.get_bind()).has_table("workflow_blueprint_tasks"):
        return
    op.create_table(
        "workflow_blueprint_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workflow_id", sa.Integer(), sa.ForeignKey("workflow.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("due_offset_days", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("priority", sa.String(20), nullable=False, server_default="medium"),
        sa.Column("subtasks", sa.JSON(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_workflow_blueprint_tasks_workflow_id", "workflow_blueprint_tasks", ["workflow_id"])


def downgrade() -> None:
    if inspect(op.get_bind()).has_table("workflow_blueprint_tasks"):
        op.drop_index("ix_workflow_blueprint_tasks_workflow_id", table_name="workflow_blueprint_tasks")
        op.drop_table("workflow_blueprint_tasks")
