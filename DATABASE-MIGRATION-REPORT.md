# Database Migration Report (Laravel 13 → FastAPI SQLAlchemy)

- **Original Backup Audited**: `database/legacy_backup/db_backup_clean.sql` (112 MySQL tables from Laravel 13).
- **Core Tables Mapped & Migrated via Alembic (`0001_initial_schema.py`)**: 22 SQLAlchemy models covering `practices`, `users`, `staff_details`, `clients`, `hmrc_details`, `services`, `task_status`, `workflow`, `tasks`, `time_log`, `xero_invoice`, `documents`, `meeting`, `approve_changes`, `custom_fields`, `email_templates`, `inbox_mails`, `notification`, `integration_settings`, `automation_setting`, `activity_logs`, and `demo_seed_batches`.
- **Demo Isolation**: Optional UK presentation data (`CANON BUSINESS CENTRE SOS LIMITED`, `MARUTI CONSULTANCY LIMITED`, CT600/VAT/CS01 deadlines, Xero GBP invoice `INV-0001`) is tagged `is_demo=True` and removable without affecting real records.
