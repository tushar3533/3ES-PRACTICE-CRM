"""Support idempotent recurrence generation for repeating tasks."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0006_recurring_task_instances"
down_revision = "0005_client_service_allocations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    if not inspector.has_table("tasks"):
        return
    columns = {column["name"] for column in inspector.get_columns("tasks")}
    with op.batch_alter_table("tasks") as batch:
        if "not_on_weekends" not in columns:
            batch.add_column(sa.Column("not_on_weekends", sa.Boolean(), nullable=False, server_default=sa.true()))
        if "recurrence_parent_id" not in columns:
            batch.add_column(sa.Column("recurrence_parent_id", sa.Integer(), nullable=True))
            batch.create_foreign_key("fk_tasks_recurrence_parent", "tasks", ["recurrence_parent_id"], ["id"], ondelete="SET NULL")
        if "recurrence_period" not in columns:
            batch.add_column(sa.Column("recurrence_period", sa.Date(), nullable=True))
        uniques = {constraint.get("name") for constraint in inspector.get_unique_constraints("tasks")}
        if "uq_recurring_task_instance" not in uniques:
            batch.create_unique_constraint("uq_recurring_task_instance", ["recurrence_parent_id", "recurrence_period"])


def downgrade() -> None:
    if not inspect(op.get_bind()).has_table("tasks"):
        return
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns("tasks")}
    with op.batch_alter_table("tasks") as batch:
        if "uq_recurring_task_instance" in {constraint.get("name") for constraint in inspect(op.get_bind()).get_unique_constraints("tasks")}:
            batch.drop_constraint("uq_recurring_task_instance", type_="unique")
        if "recurrence_period" in columns:
            batch.drop_column("recurrence_period")
        if "recurrence_parent_id" in columns:
            batch.drop_constraint("fk_tasks_recurrence_parent", type_="foreignkey")
            batch.drop_column("recurrence_parent_id")
        if "not_on_weekends" in columns:
            batch.drop_column("not_on_weekends")
