import unittest
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from cryptography.fernet import Fernet

from app.core.config import settings
from app.models.crm_models import XeroConnection
from app.routes.xero_integration import (
    create_oauth_state,
    verify_oauth_state,
    _parse_xero_date,
)
from app.services.xero_service import (
    encrypt_token,
    decrypt_token,
    get_valid_access_token,
)


class TestXeroIntegrationUnit(unittest.TestCase):

    def test_01_oauth_state_valid(self):
        state = create_oauth_state(user_id=2, practice_id=1)
        payload = verify_oauth_state(state)
        self.assertEqual(payload["user_id"], 2)
        self.assertEqual(payload["practice_id"], 1)
        self.assertTrue(payload["nonce"])

    def test_02_oauth_state_invalid_signature(self):
        state = create_oauth_state(user_id=2, practice_id=1)
        encoded, signature = state.split(".", 1)
        changed = ("A" if signature[0] != "A" else "B") + signature[1:]
        with self.assertRaises(Exception):
            verify_oauth_state(encoded + "." + changed)

    def test_03_oauth_state_expired(self):
        state = create_oauth_state(user_id=2, practice_id=1)
        with patch(
            "app.routes.xero_integration.time.time",
            return_value=time.time() + 601,
        ):
            with self.assertRaises(Exception):
                verify_oauth_state(state)

    def test_04_token_encryption_round_trip(self):
        key = Fernet.generate_key().decode()
        with patch.object(settings, "XERO_TOKEN_ENCRYPTION_KEY", key):
            encrypted = encrypt_token("test-access-token")
            self.assertNotEqual(encrypted, "test-access-token")
            self.assertEqual(decrypt_token(encrypted), "test-access-token")

    def test_05_valid_access_token_is_reused(self):
        key = Fernet.generate_key().decode()
        with patch.object(settings, "XERO_TOKEN_ENCRYPTION_KEY", key):
            encrypted_access = encrypt_token("existing-access")
            encrypted_refresh = encrypt_token("existing-refresh")
            connection = SimpleNamespace(
                id=1,
                access_token=encrypted_access,
                refresh_token=encrypted_refresh,
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            )
            db = MagicMock()

            with patch(
                "app.services.xero_service.refresh_access_token"
            ) as refresh:
                result = get_valid_access_token(db, connection)

            self.assertEqual(result, "existing-access")
            refresh.assert_not_called()
            db.commit.assert_not_called()

    def test_06_expired_token_refresh_and_rotation(self):
        key = Fernet.generate_key().decode()
        with patch.object(settings, "XERO_TOKEN_ENCRYPTION_KEY", key):
            connection = SimpleNamespace(
                id=1,
                access_token=encrypt_token("old-access"),
                refresh_token=encrypt_token("old-refresh"),
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
                status="connected",
            )
            db = MagicMock()
            db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = connection

            with patch(
                "app.services.xero_service.refresh_access_token",
                return_value={
                    "access_token": "new-access",
                    "refresh_token": "new-refresh",
                    "expires_in": 1800,
                },
            ) as refresh:
                result = get_valid_access_token(db, connection)

            self.assertEqual(result, "new-access")
            self.assertEqual(decrypt_token(connection.access_token), "new-access")
            self.assertEqual(decrypt_token(connection.refresh_token), "new-refresh")
            self.assertEqual(connection.status, "connected")
            refresh.assert_called_once_with("old-refresh")
            db.commit.assert_called_once()

    def test_07_xero_date_parsing(self):
        parsed = _parse_xero_date("2026-12-06T00:00:00Z")
        self.assertEqual(parsed.isoformat(), "2026-12-06")

    def test_08_invalid_xero_date(self):
        self.assertIsNone(_parse_xero_date("not-a-date"))


if __name__ == "__main__":
    unittest.main()
