import os
import tempfile
import unittest


_test_data = tempfile.TemporaryDirectory(prefix="gymmaster-test-")
os.environ["GYMMASTER_DB"] = os.path.join(_test_data.name, "test.sqlite3")

from starter.app import app


class GymMasterTestCase(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def login(self, email):
        response = self.client.post(
            "/api/login",
            json={"email": email, "password": "123456"},
        )
        self.assertEqual(response.status_code, 200)
