import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="3es_uk_uploads_")

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.models.crm_models import AutomationSetting, User  # noqa: E402


class TestLaravelMigratedCRM(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)

    def _login(self, email: str, password: str) -> dict:
        r = self.client.post("/api/v1/auth/login", json={"email": email, "password": password})
        self.assertEqual(r.status_code, 200, r.text)
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    def test_01_bootstrap_and_admin(self):
        self.assertTrue(self.client.get("/api/v1/auth/bootstrap-status").json()["needs_bootstrap"])
        r = self.client.post("/api/v1/auth/bootstrap", json={"first_name": "3ES", "last_name": "Admin", "email": "admin@3es-uk.local", "password": "StrongPassword123!"})
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["user"]["role"], "admin")
        self.assertEqual(self.client.post("/api/v1/auth/bootstrap", json={"first_name": "Rogue", "email": "x@x.com", "password": "StrongPassword123!"}).status_code, 409)

    def test_02_uk_practice_modules_end_to_end(self):
        adm = self._login("admin@3es-uk.local", "StrongPassword123!")
        p = self.client.post("/api/v1/practices", headers=adm, json={"name": "London Practice", "code": "LON", "email": "lon@3es.co.uk"}).json()
        self.client.post("/api/v1/users", headers=adm, json={"practice_id": p["id"], "email": "prac@3es.co.uk", "first_name": "Partner", "password": "PartnerPassword123!", "role": "practice"})
        prac = self._login("prac@3es.co.uk", "PartnerPassword123!")

        stf = self.client.post("/api/v1/staff", headers=prac, json={"employee_code": "STF-01", "full_name": "Amelia Clarke", "email": "amelia@3es.co.uk", "job_title": "Senior CPA", "hourly_rate": 95.0, "create_user_account": True, "password": "StaffPassword123!"}).json()
        cl = self.client.post("/api/v1/clients", headers=prac, json={"client_code": "CL-001", "company_name": "CANON BUSINESS CENTRE SOS LIMITED", "contact_name": "Rajesh Patel", "email": "rajesh@canon.co.uk", "client_type": "private_limited_company", "company_number": "14981602", "create_portal_user": True, "portal_password": "ClientPassword123!"}).json()

        wf = self.client.post("/api/v1/workflows", headers=prac, json={"client_id": cl["id"], "service_name": "CT600 Return", "name": "CT600 Year End"}).json()
        t = self.client.post("/api/v1/tasks", headers=prac, json={"workflow_id": wf["id"], "client_id": cl["id"], "assigned_staff_id": stf["id"], "title": "Submit CT600", "is_recurring": True, "recurrence_rule": "annually"}).json()
        self.client.patch(f"/api/v1/tasks/{t['id']}", headers=prac, json={"task_status_label": "Completed"})

        today = date.today()
        self.client.post("/api/v1/timelogs", headers=prac, json={"staff_id": stf["id"], "client_id": cl["id"], "task_id": t["id"], "log_date": today.isoformat(), "hours": 3.0, "hourly_rate": 95.0})
        inv = self.client.post("/api/v1/xero/invoices", headers=prac, json={"client_id": cl["id"], "invoice_number": "INV-0001", "issue_date": today.isoformat(), "due_date": (today + timedelta(days=30)).isoformat(), "subtotal": 500.0, "vat_rate": 20.0, "currency": "GBP"}).json()
        self.assertEqual(inv["total_amount"], 600.0)

        self.client.post("/api/v1/hmrc/deadlines", headers=prac, json={"client_id": cl["id"], "tax_type": "CT600", "reference_code": "14981602", "due_date": (today + timedelta(days=14)).isoformat(), "amount_due": 4250.0})
        self.client.post("/api/v1/tools/meetings", headers=prac, json={"client_id": cl["id"], "title": "Tax Review", "meeting_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(), "phone_number": "+44 20 7946 0301"})
        self.client.post("/api/v1/emails/send", headers=prac, json={"client_id": cl["id"], "recipient_email": "rajesh@canon.co.uk", "subject": "Records", "body": "Please upload"})

        prof = self.client.get("/api/v1/profitability", headers=prac).json()
        self.assertEqual(prof[0]["invoiced_gbp"], 600.0)
        self.assertEqual(len(self.client.get("/api/v1/search?q=CANON", headers=prac).json()["clients"]), 1)
        self.assertEqual(self.client.get("/api/v1/reports/clients.csv", headers=prac).status_code, 200)

        portal = self._login("rajesh@canon.co.uk", "ClientPassword123!")
        pdash = self.client.get("/api/v1/dashboards/client-portal", headers=portal).json()
        self.assertEqual(pdash["kpis"]["tax_liabilities_gbp"], 4250.0)
        updated = self.client.patch("/api/v1/dashboards/client-portal/company-details", headers=portal, json={"phone": "+44 20 7000 0000", "vat_number": "GB-123456789"})
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["client"]["vat_number"], "GB-123456789")
        self.assertEqual(self.client.get("/api/v1/dashboards/client-portal", headers=portal).json()["client"]["phone"], "+44 20 7000 0000")

    def test_03_demo_seed_and_clear(self):
        adm = self._login("admin@3es-uk.local", "StrongPassword123!")
        res = self.client.post("/api/v1/admin/demo-seed", headers=adm).json()
        self.assertEqual(res["status"], "seeded")
        clr = self.client.delete("/api/v1/admin/demo-seed", headers=adm).json()
        self.assertEqual(clr["status"], "cleared")


    def test_04_subtasks_permissions_and_legacy_import(self):
        adm = self._login("admin@3es-uk.local", "StrongPassword123!")
        tasks = self.client.get("/api/v1/tasks", headers=adm).json()
        tid = tasks[0]["id"]
        sub = self.client.post(f"/api/v1/tasks/{tid}/subtasks?title=Check+UTR", headers=adm).json()
        self.assertEqual(sub["title"], "Check UTR")
        self.client.patch(f"/api/v1/subtasks/{sub['id']}?is_completed=true", headers=adm)
        self.client.post(f"/api/v1/tasks/{tid}/notes?note_text=Verified+with+client", headers=adm)
        det = self.client.get(f"/api/v1/tasks/{tid}/details", headers=adm).json()
        self.assertEqual(len(det["subtasks"]), 1)
        self.assertTrue(det["subtasks"][0]["is_completed"])
        self.assertEqual(len(det["notes"]), 1)

        users = self.client.get("/api/v1/users", headers=adm).json()
        uid = users[0]["id"]
        perms = self.client.get(f"/api/v1/permissions/{uid}", headers=adm).json()
        self.assertGreaterEqual(len(perms), 9)
        self.assertEqual(self.client.put(f"/api/v1/permissions/{uid}", headers=adm, json=perms).status_code, 200)

        imp = self.client.post("/api/v1/admin/import-legacy-sql", headers=adm).json()
        self.assertEqual(imp["status"], "imported")
        self.assertGreaterEqual(imp["imported_counts"]["clients"], 1)

    def test_05_client_dossier_sections_and_portal_isolation(self):
        admin = self._login("admin@3es-uk.local", "StrongPassword123!")
        practice = self._login("prac@3es.co.uk", "PartnerPassword123!")
        client = self._login("rajesh@canon.co.uk", "ClientPassword123!")
        clients = self.client.get("/api/v1/clients?search=CANON", headers=practice).json()["items"]
        client_id = next(c["id"] for c in clients if c["email"] == "rajesh@canon.co.uk")

        saved = self.client.put(
            f"/api/v1/clients/{client_id}/sections/company_details",
            headers=client,
            json={"data": {"registered_address": "1 Example Street", "company_number": "14981602"}, "status": "complete"},
        )
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertIn("data", saved.json(), saved.text)
        self.assertEqual(saved.json()["data"]["registered_address"], "1 Example Street")
        self.assertEqual(saved.json()["status"], "complete")
        self.assertEqual(self.client.put(
            f"/api/v1/clients/{client_id}/sections/client_internal",
            headers=client,
            json={"data": {"private_note": "not for portal"}},
        ).status_code, 403)
        self.assertEqual(self.client.get(f"/api/v1/clients/{client_id}/sections", headers=client).json()[0]["section_key"], "company_details")

        other_practice = self.client.post("/api/v1/practices", headers=admin, json={"name": "Other Practice", "code": "OTHER", "email": "other@example.test"}).json()
        other_client = self.client.post("/api/v1/clients", headers=admin, json={"practice_id": other_practice["id"], "client_code": "OTHER-1", "company_name": "Other Ltd", "contact_name": "Other User", "email": "other-client@example.test"}).json()
        self.client.post("/api/v1/users", headers=admin, json={"practice_id": other_practice["id"], "email": "other-practitioner@example.test", "first_name": "Other", "password": "OtherPractice123!", "role": "practice"})
        self.assertEqual(self.client.get(f"/api/v1/clients/{other_client['id']}/sections", headers=practice).status_code, 404)
        same_practice_client = self.client.post("/api/v1/clients", headers=practice, json={"client_code": "CL-OTHER", "company_name": "Same Practice Ltd", "contact_name": "Another Person", "email": "another@example.test"}).json()
        self.assertEqual(self.client.get(f"/api/v1/clients/{same_practice_client['id']}/summary", headers=client).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/clients/{client_id}/sections/company_details", headers=practice).json()["deleted"], True)
        self.assertEqual(self.client.get(f"/api/v1/clients/{client_id}/sections", headers=practice).json(), [])

        client_upload = self.client.post("/api/v1/documents", headers=client, data={"title": "Source records", "doc_type": "client_upload", "is_portal_visible": "true"}, files={"file": ("source.txt", b"client file", "text/plain")})
        self.assertEqual(client_upload.status_code, 201, client_upload.text)
        blocked_upload = self.client.post("/api/v1/documents", headers=client, data={"title": "Resource", "doc_type": "resource"}, files={"file": ("resource.txt", b"x", "text/plain")})
        self.assertEqual(blocked_upload.status_code, 403)

        self.client.post("/api/v1/hmrc/deadlines", headers=practice, json={"client_id": client_id, "tax_type": "VAT", "due_date": date.today().isoformat(), "amount_due": 0})
        self.client.post("/api/v1/hmrc/deadlines", headers=admin, json={"practice_id": other_practice["id"], "client_id": other_client["id"], "tax_type": "VAT", "due_date": date.today().isoformat(), "amount_due": 0})
        db = SessionLocal()
        try:
            practice_user = db.query(User).filter_by(email="prac@3es.co.uk").first()
            db.add(AutomationSetting(practice_id=practice_user.practice_id, rule_key="deadline_reminder", rule_label="Upcoming deadlines", is_enabled=True, days_before=0))
            db.add(AutomationSetting(practice_id=other_practice["id"], rule_key="deadline_reminder", rule_label="Other practice deadline", is_enabled=True, days_before=0))
            db.commit()
        finally:
            db.close()
        recurring_task = self.client.post("/api/v1/tasks", headers=practice, json={"client_id": client_id, "title": "Monthly bookkeeping", "due_date": date.today().isoformat(), "is_recurring": True, "recurrence_rule": "monthly"})
        self.assertEqual(recurring_task.status_code, 201, recurring_task.text)
        first_run = self.client.post("/api/v1/automation/run", headers=practice).json()
        second_run = self.client.post("/api/v1/automation/run", headers=practice).json()
        self.assertEqual(first_run["notifications_created"], 2)
        self.assertEqual(second_run["notifications_created"], 0)
        self.assertEqual(second_run["duplicates_skipped"], 2)
        self.assertEqual(first_run["recurring_tasks_created"], 1)
        self.assertEqual(second_run["recurring_tasks_created"], 0)
        generated = self.client.get("/api/v1/tasks?recurring_only=true", headers=practice).json()
        self.assertTrue(any(x.get("recurrence_parent_id") == recurring_task.json()["id"] for x in generated))

        created_mail = self.client.post("/api/v1/mailbox/messages", headers=practice, json={"client_id": client_id, "direction": "inbound", "from_email": "rajesh@canon.co.uk", "to_email": "prac@3es.co.uk", "subject": "Records", "body": "Attached are the records.", "status": "received", "cc": ["manager@canon.co.uk"]})
        self.assertEqual(created_mail.status_code, 201, created_mail.text)
        mail_id = created_mail.json()["id"]
        self.assertEqual(created_mail.json()["folder"], "inbox")
        self.assertEqual(created_mail.json()["cc"], ["manager@canon.co.uk"])
        uploaded = self.client.post(f"/api/v1/mailbox/messages/{mail_id}/attachments", headers=practice, files={"file": ("records.txt", b"local attachment", "text/plain")})
        self.assertEqual(uploaded.status_code, 201, uploaded.text)
        downloaded = self.client.get(f"/api/v1/mailbox/attachments/{uploaded.json()['id']}/download", headers=practice)
        self.assertEqual(downloaded.content, b"local attachment")
        reply = self.client.post(f"/api/v1/mailbox/messages/{mail_id}/reply", headers=practice, json={"to_email": "rajesh@canon.co.uk", "subject": "Re: Records", "body": "Thanks, received."})
        self.assertEqual(reply.status_code, 201, reply.text)
        self.assertEqual(reply.json()["folder"], "drafts")
        self.assertEqual(self.client.patch(f"/api/v1/mailbox/messages/{mail_id}", headers=practice, json={"folder": "archive", "is_read": True}).json()["folder"], "archive")

        service = self.client.post("/api/v1/services", headers=practice, json={"name": "Annual Accounts", "slug": "annual-accounts", "default_fee": 800}).json()
        allocation = self.client.post(f"/api/v1/clients/{client_id}/services", headers=practice, json={"service_id": service["id"], "fee": 950, "frequency": "annual"})
        self.assertEqual(allocation.status_code, 201, allocation.text)
        self.assertEqual(allocation.json()["fee"], 950)
        self.assertEqual(self.client.get(f"/api/v1/clients/{client_id}/services", headers=practice).json()[0]["service_name"], "Annual Accounts")
        self.assertEqual(self.client.post(f"/api/v1/clients/{client_id}/services", headers=practice, json={"service_id": service["id"], "fee": 950}).status_code, 409)
        disabled = self.client.patch(f"/api/v1/clients/services/allocations/{allocation.json()['id']}", headers=practice, json={"service_id": service["id"], "fee": 950, "frequency": "annual", "is_enabled": False})
        self.assertEqual(disabled.status_code, 200, disabled.text)
        self.assertEqual(self.client.get(f"/api/v1/clients/{client_id}/services", headers=practice).json(), [])

        template = self.client.post("/api/v1/workflows", headers=practice, json={"name": "VAT Quarterly Return", "service_name": "VAT", "target_days": 30, "client_id": None})
        self.assertEqual(template.status_code, 201, template.text)
        template_id = template.json()["id"]
        step = self.client.post(f"/api/v1/workflows/{template_id}/steps", headers=practice, json={"title": "Review VAT records", "due_offset_days": 5, "priority": "high", "subtasks": ["Check invoices", "Reconcile payments"]})
        self.assertEqual(step.status_code, 201, step.text)
        instance = self.client.post(f"/api/v1/workflows/{template_id}/start", headers=practice, json={"client_id": client_id, "start_date": date.today().isoformat()})
        self.assertEqual(instance.status_code, 201, instance.text)
        self.assertEqual(len(instance.json()["tasks"]), 1)
        self.assertEqual(instance.json()["tasks"][0]["due_date"], (date.today() + timedelta(days=5)).isoformat())
        details = self.client.get(f"/api/v1/tasks/{instance.json()['tasks'][0]['id']}/details", headers=practice).json()
        self.assertEqual([x["title"] for x in details["subtasks"]], ["Check invoices", "Reconcile payments"])


if __name__ == "__main__":
    unittest.main()
