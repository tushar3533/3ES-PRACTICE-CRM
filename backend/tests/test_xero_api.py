import os
import tempfile

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="xero_test_uploads_")

import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.core.database import Base, engine
from app.core.config import settings
from app.models.crm_models import (
    User, Client, XeroConnection, XeroContact, XeroInvoice
)
from app.routes.xero_integration import get_db


class TestXeroAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)

    def setUp(self):
        self.db = next(get_db())
        self.client_ids = []

        practice = self.client.post(
            "/api/v1/auth/bootstrap",
            json={
                "first_name": "Test",
                "last_name": "Admin",
                "email": "xero-admin@test.local",
                "password": "StrongPassword123!"
            },
        )
        # Reuse an existing test admin if bootstrap is already complete.
        if practice.status_code == 201:
            admin_token = practice.json()["user"]
        else:
            admin_token = None

        from app.models.crm_models import Practice
        self.practice = self.db.query(Practice).filter_by(
            code="XERO-TEST"
        ).first()
        if not self.practice:
            self.practice = Practice(
                name="Xero Test Practice",
                code="XERO-TEST",
                email="xero-practice@test.local"
            )
            self.db.add(self.practice)
            self.db.commit()
            self.db.refresh(self.practice)

        self.user = self.db.query(User).filter_by(
            email="xero-practice@test.local"
        ).first()
        if not self.user:
            from app.core.security import hash_password
            self.user = User(
                practice_id=self.practice.id,
                email="xero-practice@test.local",
                first_name="Xero",
                last_name="Tester",
                password_hash=hash_password("StrongPassword123!"),
                role="practice",
                status="active",
            )
            self.db.add(self.user)
            self.db.commit()
            self.db.refresh(self.user)

        login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "xero-practice@test.local",
                "password": "StrongPassword123!"
            },
        )
        self.assertEqual(login.status_code, 200, login.text)
        self.headers = {
            "Authorization": f"Bearer {login.json()['access_token']}"
        }

        self.connection = self.db.query(XeroConnection).filter_by(
            practice_id=self.practice.id,
            tenant_id="xero-test-tenant",
        ).first()

        if self.connection is None:
            self.connection = XeroConnection(
                practice_id=self.practice.id,
                tenant_id="xero-test-tenant",
                tenant_name="Xero Test Organisation",
                access_token="encrypted-access",
                refresh_token="encrypted-refresh",
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
                status="connected",
            )
            self.db.add(self.connection)
        else:
            self.connection.tenant_name = "Xero Test Organisation"
            self.connection.access_token = "encrypted-access"
            self.connection.refresh_token = "encrypted-refresh"
            self.connection.expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
            self.connection.status = "connected"

        self.db.commit()
        self.db.refresh(self.connection)

    def tearDown(self):
        self.db.rollback()
        self.db.close()

    def test_01_contacts_endpoint_requires_authentication(self):
        response = self.client.get("/api/v1/xero/contacts")
        self.assertEqual(response.status_code, 401)

    def test_02_connections_are_practice_scoped(self):
        response = self.client.get(
            "/api/v1/xero/connections",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(
            any(
                item["id"] == self.connection.id
                for item in response.json()
            )
        )

    @patch("app.routes.xero_integration.xero_api_get")
    @patch("app.routes.xero_integration.get_valid_access_token")
    def test_03_sync_imports_contacts_and_invoices(
        self, mock_token, mock_xero
    ):
        mock_token.return_value = "mock-access-token"

        mock_xero.side_effect = [
            {
                "Contacts": [{
                    "ContactID": "contact-123",
                    "Name": "Test Xero Client",
                    "EmailAddress": "client@xero.test",
                    "Phones": [],
                }]
            },
            {
                "Invoices": [{
                    "InvoiceID": "invoice-123",
                    "InvoiceNumber": "XERO-001",
                    "DateString": "2026-12-06",
                    "DueDateString": "2026-12-13",
                    "Contact": {"ContactID": "contact-123"},
                    "SubTotal": 100,
                    "TotalTax": 20,
                    "Total": 120,
                    "AmountPaid": 0,
                    "CurrencyCode": "GBP",
                    "Status": "AUTHORISED",
                }]
            },
        ]

        response = self.client.post(
            f"/api/v1/xero/sync?connection_id={self.connection.id}",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["records_synced"], 2)

        contacts = self.client.get(
            "/api/v1/xero/contacts",
            headers=self.headers,
        ).json()
        invoices = self.client.get(
            "/api/v1/xero/invoices",
            headers=self.headers,
        ).json()

        self.assertEqual(len(contacts), 1)
        self.assertEqual(len(invoices), 1)
        self.assertEqual(invoices[0]["invoice_number"], "XERO-001")

    def test_04_contact_matching_links_invoice(self):
        client = Client(
            practice_id=self.practice.id,
            client_code="XERO-CLIENT-1",
            company_name="Matched Client",
            contact_name="Matched Client",
            email="matched@xero.test",
        )
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)

        contact = XeroContact(
            practice_id=self.practice.id,
            connection_id=self.connection.id,
            contact_id="contact-match",
            customer_name="Matched Client",
            email="matched@xero.test",
            status="unmatched",
        )
        self.db.add(contact)
        self.db.commit()
        self.db.refresh(contact)

        invoice = XeroInvoice(
            practice_id=self.practice.id,
            connection_id=self.connection.id,
            xero_invoice_id="invoice-match",
            xero_contact_id="contact-match",
            invoice_number="MATCH-001",
            issue_date=date(2026, 12, 6),
            due_date=date(2026, 12, 13),
            subtotal=100,
            total_amount=100,
            currency="GBP",
            status="DRAFT",
            xero_sync_status="synced",
        )
        self.db.add(invoice)
        self.db.commit()

        response = self.client.post(
            f"/api/v1/xero/contacts/{contact.id}/match"
            f"?client_id={client.id}",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)

        self.db.refresh(invoice)
        self.assertEqual(invoice.client_id, client.id)

    def test_05_disconnect_retains_imported_records(self):
        contact = XeroContact(
            practice_id=self.practice.id,
            connection_id=self.connection.id,
            contact_id="retained-contact",
            customer_name="Retained Client",
            status="unmatched",
        )
        self.db.add(contact)
        self.db.commit()

        response = self.client.delete(
            f"/api/v1/xero/connections/{self.connection.id}",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)

        self.db.refresh(self.connection)
        self.assertEqual(self.connection.status, "disconnected")
        self.assertIsNone(self.connection.access_token)
        self.assertIsNotNone(
            self.db.query(XeroContact)
            .filter_by(contact_id="retained-contact")
            .first()
        )


if __name__ == "__main__":
    unittest.main()
