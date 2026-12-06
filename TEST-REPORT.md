# Test Report

## Executed in Sandbox VM
1. `python3 -m compileall -q backend/app backend/alembic` — **PASSED** (0 syntax errors).
2. `python3 backend/tests/run_vm_tests.py` — **PASSED (3/3 suites)**:
   - `test_01_bootstrap_and_admin`: Verified `/auth/bootstrap-status`, one-time Admin bootstrap, and `409` lock.
   - `test_02_uk_practice_modules_end_to_end`: Verified Practice, Staff, Client + Portal user, Workflow + Recurring Task, TimeLog, Xero GBP Invoice (20% VAT), HMRC CT600 Deadline, SMS Meeting, Email Queue, Profitability, and Client Portal.
   - `test_03_demo_seed_and_clear`: Verified isolated UK demo seed & clear.

## Run on Target Machine
`npm run build` (`tsc && vite build`) and live MySQL 8.0 startup execute automatically during `.\Start-CRM.ps1`.
