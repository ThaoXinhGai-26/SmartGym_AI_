from tests.support import GymMasterTestCase

class AccessAndDashboardApiTests(GymMasterTestCase):

    def test_application_serves_frontend_from_root(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.content_type)
        response.close()

    def test_seeded_account_can_login_and_read_packages(self):
        self.login("quanly@gym.vn")
        response = self.client.get("/api/packages")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.json["items"]), 4)
        self.assertIn("Starter", [item["name"] for item in response.json["items"]])

    def test_member_cannot_read_staff_member_list(self):
        self.login("nguoitap@gym.vn")
        response = self.client.get("/api/members")
        self.assertEqual(response.status_code, 403)

    def test_trainer_and_exercise_lists_require_login(self):
        for endpoint in ("/api/trainers", "/api/exercises"):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.client.get(endpoint).status_code, 401)

        self.login("nguoitap@gym.vn")
        for endpoint in ("/api/trainers", "/api/exercises"):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.client.get(endpoint).status_code, 200)

    def test_staff_dashboard_apis_load(self):
        self.login("nhanvien@gym.vn")
        for endpoint in (
            "/api/packages",
            "/api/cards",
            "/api/bookings",
            "/api/feedback",
            "/api/workout-plans",
            "/api/payments",
            "/api/members",
            "/api/overview",
            "/api/trainers",
            "/api/exercises",
        ):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.client.get(endpoint).status_code, 200)

