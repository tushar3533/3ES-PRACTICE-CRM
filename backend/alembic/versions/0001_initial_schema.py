"""Initial 3ES Laravel 13 Migrated CRM Schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-02 00:00:00
"""
from alembic import op
from app.core.database import Base
from app.models import crm_models  # noqa: F401

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    pass
