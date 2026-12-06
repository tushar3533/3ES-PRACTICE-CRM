"""Add local mailbox folders, CC recipients, and file attachments."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0004_local_mailbox"
down_revision = "0003_automation_executions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    if inspector.has_table("mailbox_messages"):
        present = {column["name"] for column in inspector.get_columns("mailbox_messages")}
        if "folder" not in present:
            op.add_column("mailbox_messages", sa.Column("folder", sa.String(20), nullable=False, server_default="drafts"))
            op.create_index("ix_mailbox_messages_folder", "mailbox_messages", ["folder"])
        if "is_read" not in present:
            op.add_column("mailbox_messages", sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()))
        if "in_reply_to_id" not in present:
            op.add_column("mailbox_messages", sa.Column("in_reply_to_id", sa.Integer(), sa.ForeignKey("mailbox_messages.id", ondelete="SET NULL"), nullable=True))
    if not inspector.has_table("mailbox_message_cc"):
        op.create_table(
            "mailbox_message_cc",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("message_id", sa.Integer(), sa.ForeignKey("mailbox_messages.id", ondelete="CASCADE"), nullable=False),
            sa.Column("email", sa.String(200), nullable=False),
        )
        op.create_index("ix_mailbox_message_cc_message_id", "mailbox_message_cc", ["message_id"])
    if not inspector.has_table("mailbox_message_attachments"):
        op.create_table(
            "mailbox_message_attachments",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("message_id", sa.Integer(), sa.ForeignKey("mailbox_messages.id", ondelete="CASCADE"), nullable=False),
            sa.Column("file_name", sa.String(255), nullable=False),
            sa.Column("storage_path", sa.String(500), nullable=False),
            sa.Column("content_type", sa.String(150), nullable=True),
            sa.Column("file_size", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_mailbox_message_attachments_message_id", "mailbox_message_attachments", ["message_id"])


def downgrade() -> None:
    inspector = inspect(op.get_bind())
    if inspector.has_table("mailbox_message_attachments"):
        op.drop_index("ix_mailbox_message_attachments_message_id", table_name="mailbox_message_attachments")
        op.drop_table("mailbox_message_attachments")
    if inspector.has_table("mailbox_message_cc"):
        op.drop_index("ix_mailbox_message_cc_message_id", table_name="mailbox_message_cc")
        op.drop_table("mailbox_message_cc")
