import os
import tempfile
import unittest
from pathlib import Path


_test_data = tempfile.TemporaryDirectory(prefix="gymmaster-test-")
_test_db = os.path.join(_test_data.name, "test.sqlite3")
os.environ["GYMMASTER_DB"] = _test_db

from starter.app import app
from database.initialization import initialize


class GymMasterTestCase(unittest.TestCase):
    def setUp(self):
        for suffix in ("", "-wal", "-shm", "-journal"):
            Path(_test_db + suffix).unlink(missing_ok=True)
        initialize()
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def login(self, email):
        response = self.client.post(
            "/api/login",
            json={"email": email, "password": "123456"},
        )
        self.assertEqual(response.status_code, 200)

    def register_with_otp(self, payload):
        requested = self.client.post("/api/register/request-otp", json=payload)
        if requested.status_code != 200:
            return requested
        verified = self.client.post(
            "/api/register",
            json={
                "email": payload["email"],
                "phone": payload["phone"],
                "otp": requested.json["demo_otp"],
            },
        )
        return verified
