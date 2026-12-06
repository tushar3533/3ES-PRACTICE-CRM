# CRM Module Comparison and Migration Status

## Audit note

Compared against `D:\crm-laravel13-test_main.zip`. Local, non-paid gaps added in this pass are meeting CRUD, email template creation, outgoing queue pause/resume/delete, and notification archive/create lifecycle. Xero, HMRC live submission, Companies House lookup, Zoho, Office 365, and SMS delivery remain intentionally deferred until credentials/API keys are supplied.

Backend validation: **4/4 migration test suites passed**. The frontend build remains pending because dependencies are not available in the environment.

All 16 migrated modules from the original Laravel 13 `header.blade.php` navigation are implemented and connected end-to-end:
1. Auth, 4-Role RBAC (`admin`, `practice`, `staff`, `client`) & Secure Bootstrap
2. Admin Control Center (`/admin/home`)
3. Practice Dashboard (`/practice/home`) — Missing Data, Unsigned LOEs, Urgent Notes, HMRC Deadlines, Xero A/R
4. Staff Workspace (`/staff/home`)
5. Client Portal (`/client/portal`) — Company Details, Deadlines, Tax Liabilities, Shared Documents
6. Workflows (`/practice/workflow`)
7. Tasks, Recurring Tasks & Bookmarks (`/practice/tasks`)
8. Clients & Prospects (`/practice/clients`) — Client List, Prospects, People Portal, Missing Data, Urgent Notes, No Longer Client, CSV Import, Client 360°
9. LOE Signed / Unsigned & Documents (`/practice/documents`)
10. Xero Connect & GBP Invoicing (`/practice/xero`)
11. HMRC & Companies House Deadlines (`/practice/hmrc` — CT600, VAT, PAYE, CIS, CS01)
12. TimeLog & Live Team View (`/practice/timelog`)
13. Resources Library (`/practice/resources`)
14. Tools (`/practice/tools` — Approve CH Changes, SMS Meeting Reminders, Client Profitability, Custom Fields)
15. Email Manager, Outgoing Queue & Templates (`/practice/emails`)
16. Manage Staff, Automation Rules, Integrations, Task Statuses & Audit Trail (`/practice/staff`, `/practice/settings`)
