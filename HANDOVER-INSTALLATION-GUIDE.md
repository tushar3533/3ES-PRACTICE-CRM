# 3ES Practice Management CRM — Handover & Installation

## Package contents
This package contains the Docker deployment project:
- `frontend/`: React + TypeScript frontend source
- `backend/`: Python + FastAPI backend, SQLAlchemy models and Alembic migrations
- `docker-compose.yml`: MySQL, backend and frontend services
- `Start-CRM.ps1` / `Stop-CRM.ps1`: Windows startup and safe stop scripts
- `.env.example`: configuration template with placeholders
- Migration and test reports

## Requirements
- Windows 10/11
- Docker Desktop with Linux containers enabled
- Internet connection for first image build
- 8 GB RAM recommended

## Install and run
1. Extract this folder to a path such as `D:\3ES-CRM-Complete-Migration`.
2. Open Docker Desktop and wait until the engine is running.
3. Open PowerShell in this folder:
   ```powershell
   cd "D:\3ES-CRM-Complete-Migration"
   ```
4. Start the CRM:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\Start-CRM.ps1
   ```
5. Open:
   - CRM: http://localhost:3000
   - API docs: http://localhost:8000/api/docs

The startup script creates a local `.env` from `.env.example` if one does not already exist, generates fresh application/database secrets, builds the images, starts the containers and waits for the backend health check.

## First administrator
On an empty database, open the CRM and follow the first-admin bootstrap screen. The backend endpoints are:
- `GET /api/v1/auth/bootstrap-status`
- `POST /api/v1/auth/bootstrap`

The first admin account is created on the new installation; it is not automatically copied from the developer's local database. After bootstrap, use the Admin account to provision Practice, Staff and Client Portal users. Do not assume the developer's E2E test accounts exist in a fresh database.

## Stop
```powershell
powershell -ExecutionPolicy Bypass -File .\Stop-CRM.ps1
```
This runs `docker compose stop` and preserves the MySQL named volume.

## Important limitations and handover notes
- This package intentionally excludes the developer's `.env`, local SQLite database, local uploads, `node_modules`, Python `.venv`, test artifacts and the legacy SQL backup.
- A fresh installation starts with its own database. Historical Laravel production data is not automatically imported by this startup procedure.
- The migration report identifies 112 tables in the legacy SQL backup and 22 core SQLAlchemy models mapped in the current Alembic schema. Full historical data migration / 112-table parity has not been established by this package.
- The latest 12/12 Playwright E2E result was run in the separate `frontend-dev-temp` development test project. It is not a claim that this Docker handover ZIP has been independently installed and tested on a clean second PC.
- Xero, HMRC live submissions, Companies House live lookup, Zoho, Office 365 and SMS delivery require credentials and separate integration testing; see `MODULE-COMPLETION-REPORT.md`.
- Before production use, review security, access controls, backups, HTTPS, secrets, data protection and integration configuration.

## Files not to send separately
Never email or upload a real `.env`, database passwords, API tokens, private keys, or production database dumps to an unapproved recipient.
