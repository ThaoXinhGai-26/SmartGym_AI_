from tests.support import GymMasterTestCase
from datetime import date, datetime, timedelta, timezone
from database import connect

class AccessAndDashboardApiTests(GymMasterTestCase):

    def test_registration_requires_valid_simulated_otp(self):
        payload = {
            "name": "Hội viên OTP",
            "email": "otp-registration@gym.vn",
            "phone": "0911999997",
            "password": "123456",
            "birthdate": "1998-08-15",
        }
        missing = self.client.post("/api/register", json=payload)
        self.assertEqual(missing.status_code, 400)

        requested = self.client.post("/api/register/request-otp", json=payload)
        self.assertEqual(requested.status_code, 200)
        otp = requested.json["demo_otp"]
        self.assertEqual(len(otp), 6)
        self.assertTrue(otp.isdigit())

        wrong = self.client.post(
            "/api/register",
            json={"email": payload["email"], "phone": payload["phone"],
                  "otp": "000000" if otp != "000000" else "000001"},
        )
        self.assertEqual(wrong.status_code, 400)

        accepted = self.client.post(
            "/api/register",
            json={"email": payload["email"], "phone": payload["phone"], "otp": otp},
        )
        self.assertEqual(accepted.status_code, 201)
        reused = self.client.post(
            "/api/register",
            json={"email": payload["email"], "phone": payload["phone"], "otp": otp},
        )
        self.assertEqual(reused.status_code, 400)

    def test_registration_rejects_underage_member_and_accepts_age_thirteen(self):
        today = date.today()
        twelve_years_ago = today.replace(year=today.year - 12)
        thirteen_years_ago = today.replace(year=today.year - 13)
        base = {
            "name": "Hội viên đăng ký",
            "phone": "0911999998",
            "password": "123456",
        }
        rejected = self.register_with_otp(
            {**base, "email": "underage@gym.vn", "birthdate": twelve_years_ago.isoformat()}
        )
        self.assertEqual(rejected.status_code, 400)
        self.assertIn("13 tuổi", rejected.json["error"])

        accepted = self.register_with_otp(
            {**base, "email": "age-thirteen@gym.vn", "birthdate": thirteen_years_ago.isoformat()}
        )
        self.assertEqual(accepted.status_code, 201)
        self.assertEqual(accepted.json["user"]["birthdate"], thirteen_years_ago.isoformat())

    def test_profile_rejects_future_birthdate(self):
        self.login("nguoitap@gym.vn")
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        response = self.client.put(
            "/api/profile",
            json={
                "name": "Nguyễn Văn Hội",
                "email": "nguoitap@gym.vn",
                "phone": "0911000001",
                "birthdate": tomorrow,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Ngày sinh không được", response.json["error"])

    def test_profile_rejects_birthdate_under_thirteen(self):
        self.login("nguoitap@gym.vn")
        underage = date.today().replace(year=date.today().year - 12).isoformat()
        response = self.client.put(
            "/api/profile",
            json={
                "name": "Nguyễn Văn Hội",
                "email": "nguoitap@gym.vn",
                "phone": "0911000001",
                "birthdate": underage,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("13 tuổi", response.json["error"])

    def test_profile_rejects_unrecognized_gender(self):
        self.login("nguoitap@gym.vn")
        response = self.client.put(
            "/api/profile",
            json={
                "name": "Nguyễn Văn Hội",
                "email": "nguoitap@gym.vn",
                "phone": "0911000001",
                "birthdate": "1995-05-10",
                "gender": "abc",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Giới tính không hợp lệ", response.json["error"])

    def test_member_can_reset_password_with_simulated_otp(self):
        unknown = self.client.post(
            "/api/forgot-password",
            json={"email": "not-found@gym.vn", "phone": "0911999999"},
        )
        known = self.client.post(
            "/api/forgot-password",
            json={"email": "nguoitap@gym.vn", "phone": "0911000001"},
        )
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(known.status_code, 200)
        self.assertEqual(unknown.json["message"], known.json["message"])
        otp = known.json["demo_otp"]
        self.assertEqual(len(otp), 6)
        self.assertTrue(otp.isdigit())

        rejected = self.client.post(
            "/api/reset-password",
            json={
                "email": "nguoitap@gym.vn",
                "phone": "0911000001",
                "otp": "000000" if otp != "000000" else "000001",
                "new_password": "NewPass123",
            },
        )
        self.assertEqual(rejected.status_code, 400)

        reset = self.client.post(
            "/api/reset-password",
            json={
                "email": "nguoitap@gym.vn",
                "phone": "0911000001",
                "otp": otp,
                "new_password": "NewPass123",
            },
        )
        self.assertEqual(reset.status_code, 200)
        reused = self.client.post(
            "/api/reset-password",
            json={
                "email": "nguoitap@gym.vn",
                "phone": "0911000001",
                "otp": otp,
                "new_password": "AnotherPass123",
            },
        )
        self.assertEqual(reused.status_code, 400)
        self.assertEqual(
            self.client.post(
                "/api/login",
                json={"email": "nguoitap@gym.vn", "password": "NewPass123"},
            ).status_code,
            200,
        )

    def test_password_reset_otp_expires_and_locks_after_five_wrong_attempts(self):
        response = self.client.post(
            "/api/forgot-password",
            json={"email": "nguoitap@gym.vn", "phone": "0911000001"},
        )
        otp = response.json["demo_otp"]
        connection = connect()
        try:
            connection.execute(
                "UPDATE password_reset_otps SET expires_at=? WHERE user_id=1",
                ((datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(),),
            )
            connection.commit()
        finally:
            connection.close()
        expired = self.client.post(
            "/api/reset-password",
            json={
                "email": "nguoitap@gym.vn",
                "phone": "0911000001",
                "otp": otp,
                "new_password": "NewPass123",
            },
        )
        self.assertEqual(expired.status_code, 400)
        self.assertIn("hết hạn", expired.json["error"])

        response = self.client.post(
            "/api/forgot-password",
            json={"email": "nguoitap@gym.vn", "phone": "0911000001"},
        )
        otp = response.json["demo_otp"]
        wrong_otp = "000000" if otp != "000000" else "000001"
        for attempt in range(5):
            rejected = self.client.post(
                "/api/reset-password",
                json={
                    "email": "nguoitap@gym.vn",
                    "phone": "0911000001",
                    "otp": wrong_otp,
                    "new_password": "NewPass123",
                },
            )
            self.assertEqual(rejected.status_code, 400)
        locked = self.client.post(
            "/api/reset-password",
            json={
                "email": "nguoitap@gym.vn",
                "phone": "0911000001",
                "otp": otp,
                "new_password": "NewPass123",
            },
        )
        self.assertEqual(locked.status_code, 400)
        self.assertIn("OTP không hợp lệ", locked.json["error"])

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

