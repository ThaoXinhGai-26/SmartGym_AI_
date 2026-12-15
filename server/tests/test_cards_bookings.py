from datetime import date, datetime, timedelta, timezone

from tests.support import GymMasterTestCase
from database import connect


class CardsAndBookingsApiTests(GymMasterTestCase):

    def test_member_registration_saves_selected_gender(self):
        registration = self.register_with_otp(
            {
                "name": "Hội viên kiểm tra giới tính",
                "email": "gender-test@gym.vn",
                "phone": "0999999998",
                "password": "123456",
                "gender": "Nữ",
                "birthdate": "1998-08-15",
            }
        )

        self.assertEqual(registration.status_code, 201)
        self.assertEqual(registration.json["user"]["gender"], "Nữ")

    def test_member_can_register_different_packages_but_not_duplicate_active_package(self):
        self.login("nguoitap@gym.vn")
        first = self.client.post(
            "/api/checkout",
            json={"package_id": 1, "method": "cash"},
        )
        self.assertEqual(first.status_code, 201)

        duplicate = self.client.post(
            "/api/checkout",
            json={"package_id": 1, "method": "qr"},
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertIn("đã có gói này còn hạn", duplicate.json["error"])

        different = self.client.post(
            "/api/checkout",
            json={"package_id": 3, "method": "qr"},
        )
        self.assertEqual(different.status_code, 201)

    def test_staff_cannot_create_duplicate_active_package_card(self):
        self.login("nhanvien@gym.vn")
        payload = {
            "member_id": 1,
            "package_id": 2,
            "issued_at": date.today().isoformat(),
            "expires_at": (date.today() + timedelta(days=30)).isoformat(),
        }
        rejected = self.client.post("/api/cards", json=payload)
        self.assertEqual(rejected.status_code, 409)

        payload["package_id"] = 1
        accepted = self.client.post("/api/cards", json=payload)
        self.assertEqual(accepted.status_code, 201)

    def test_staff_can_extend_lock_unlock_and_delete_card(self):
        self.login("nhanvien@gym.vn")
        today = date.today()
        created = self.client.post(
            "/api/cards",
            json={
                "member_id": 1,
                "package_id": 1,
                "issued_at": today.isoformat(),
                "expires_at": (today + timedelta(days=30)).isoformat(),
            },
        )
        self.assertEqual(created.status_code, 201)
        card_id = created.json["item"]["id"]
        original_expiry = created.json["item"]["expires_at"]

        extended = self.client.put(
            f"/api/cards/{card_id}",
            json={"action": "extend"},
        )
        self.assertEqual(extended.status_code, 200)
        self.assertGreater(extended.json["item"]["expires_at"], original_expiry)

        locked = self.client.put(
            f"/api/cards/{card_id}",
            json={"lock_reason": "Vi phạm nội quy phòng tập", "lock_note": "Kiểm thử"},
        )
        self.assertEqual(locked.status_code, 200)
        self.assertEqual(locked.json["item"]["locked"], 1)
        self.assertEqual(locked.json["item"]["lock_reason"], "Vi phạm nội quy phòng tập: Kiểm thử")
        unlocked = self.client.put(f"/api/cards/{card_id}", json={"locked": False})
        self.assertEqual(unlocked.json["item"]["locked"], 0)

        deleted = self.client.delete(f"/api/cards/{card_id}")
        self.assertEqual(deleted.status_code, 200)
        remaining_ids = [item["id"] for item in self.client.get("/api/cards").json["items"]]
        self.assertNotIn(card_id, remaining_ids)

    def test_staff_creation_and_member_checkout_reuse_missing_card_id(self):
        connection = connect()
        try:
            existing_ids = {
                row["id"] for row in connection.execute("SELECT id FROM cards").fetchall()
            }
            temporary_ids = (max(existing_ids, default=0) + 10, max(existing_ids, default=0) + 11)
            for card_id in temporary_ids:
                connection.execute(
                    """INSERT INTO cards (id,member_id,package_id,issued_at,expires_at)
                       VALUES (?,1,3,?,?)""",
                    (card_id, date.today().isoformat(),
                     (date.today() + timedelta(days=30)).isoformat()),
                )
            connection.execute("DELETE FROM cards WHERE id=?", (temporary_ids[0],))
            connection.commit()
            existing_ids.update(temporary_ids[1:])
            expected_id = 1
            while expected_id in existing_ids:
                expected_id += 1
        finally:
            connection.close()

        try:
            self.login("nhanvien@gym.vn")
            created = self.client.post(
                "/api/cards",
                json={
                    "member_id": 1,
                    "package_id": 1,
                    "issued_at": date.today().isoformat(),
                    "expires_at": (date.today() + timedelta(days=30)).isoformat(),
                },
            )
            self.assertEqual(created.status_code, 201)
            self.assertEqual(created.json["item"]["id"], expected_id)
            self.assertEqual(self.client.delete(f"/api/cards/{expected_id}").status_code, 200)

            self.client.post("/api/logout", json={})
            self.login("nguoitap@gym.vn")
            checkout = self.client.post(
                "/api/checkout",
                json={"package_id": 1, "method": "cash"},
            )
            self.assertEqual(checkout.status_code, 201)
            self.assertEqual(checkout.json["item"]["card_id"], expected_id)
        finally:
            connection = connect()
            try:
                connection.execute(
                    "DELETE FROM cards WHERE id IN (?,?,?)",
                    (expected_id, temporary_ids[0], temporary_ids[1]),
                )
                connection.commit()
            finally:
                connection.close()

    def test_member_cannot_book_outside_trainer_working_hours(self):
        self.login("nhanvien@gym.vn")
        today = date.today()
        card = self.client.post(
            "/api/cards",
            json={
                "member_id": 1,
                "package_id": 1,
                "issued_at": today.isoformat(),
                "expires_at": (today + timedelta(days=30)).isoformat(),
            },
        )
        self.assertEqual(card.status_code, 201)

        self.client.post("/api/logout", json={})
        self.login("nguoitap@gym.vn")
        rejected = self.client.post(
            "/api/bookings",
            json={
                "package_id": 1,
                "trainer_id": 1,
                "booking_date": (today + timedelta(days=5)).isoformat(),
                "booking_time": "13:30",
            },
        )
        self.assertEqual(rejected.status_code, 400)
        self.assertIn("ngoài giờ làm việc", rejected.json["error"])

        rejected_afternoon = self.client.post(
            "/api/bookings",
            json={
                "package_id": 1,
                "trainer_id": 2,
                "booking_date": (today + timedelta(days=6)).isoformat(),
                "booking_time": "10:30",
            },
        )
        self.assertEqual(rejected_afternoon.status_code, 400)
        self.assertIn("ngoài giờ làm việc", rejected_afternoon.json["error"])

        accepted = self.client.post(
            "/api/bookings",
            json={
                "package_id": 1,
                "trainer_id": 3,
                "booking_date": (today + timedelta(days=7)).isoformat(),
                "booking_time": "21:00",
            },
        )
        self.assertEqual(accepted.status_code, 201)

    def test_staff_can_lock_card_without_reason_is_rejected(self):
        self.login("nhanvien@gym.vn")
        today = date.today()
        created = self.client.post(
            "/api/cards",
            json={
                "member_id": 1,
                "package_id": 1,
                "issued_at": today.isoformat(),
                "expires_at": (today + timedelta(days=30)).isoformat(),
            },
        )
        card_id = created.json["item"]["id"]
        response = self.client.put(f"/api/cards/{card_id}", json={"locked": True})
        self.assertEqual(response.status_code, 400)
        other_without_note = self.client.put(
            f"/api/cards/{card_id}",
            json={"lock_reason": "Khác"},
        )
        self.assertEqual(other_without_note.status_code, 400)
        self.client.delete(f"/api/cards/{card_id}")

    def test_locked_member_is_restricted_and_sees_reason(self):
        self.login("nhanvien@gym.vn")
        today = date.today()
        created = self.client.post(
            "/api/cards",
            json={
                "member_id": 1,
                "package_id": 1,
                "issued_at": today.isoformat(),
                "expires_at": (today + timedelta(days=30)).isoformat(),
            },
        )
        card_id = created.json["item"]["id"]
        self.client.put(
            f"/api/cards/{card_id}",
            json={"lock_reason": "Gây mất trật tự"},
        )

        self.client.post("/api/logout", json={})
        self.login("nguoitap@gym.vn")
        session_user = self.client.get("/api/session").json["user"]
        self.assertEqual(session_user["locked_cards"][0]["lock_reason"], "Gây mất trật tự")
        self.assertEqual(self.client.get("/api/packages").status_code, 403)
        self.assertEqual(self.client.post("/api/logout", json={}).status_code, 200)

        self.login("nhanvien@gym.vn")
        self.client.delete(f"/api/cards/{card_id}")

    def test_locked_card_is_deleted_after_seven_days(self):
        self.login("nhanvien@gym.vn")
        today = date.today()
        created = self.client.post(
            "/api/cards",
            json={
                "member_id": 1,
                "package_id": 1,
                "issued_at": today.isoformat(),
                "expires_at": (today + timedelta(days=30)).isoformat(),
            },
        )
        card_id = created.json["item"]["id"]
        self.client.put(
            f"/api/cards/{card_id}",
            json={"lock_reason": "Chưa thanh toán"},
        )
        connection = connect()
        try:
            expired_at = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat(timespec="seconds")
            connection.execute("UPDATE cards SET locked_at=? WHERE id=?", (expired_at, card_id))
            connection.commit()
        finally:
            connection.close()

        remaining_ids = [item["id"] for item in self.client.get("/api/cards").json["items"]]
        self.assertNotIn(card_id, remaining_ids)

    def test_member_cannot_book_new_online_membership_until_staff_confirms_payment(self):
        registration = self.register_with_otp(
            {
                "name": "Hội viên mới",
                "email": "hoivienmoi@gym.vn",
                "phone": "0912345678",
                "password": "123456",
                "birthdate": "1998-08-15",
            }
        )
        self.assertEqual(registration.status_code, 201)
        checkout = self.client.post(
            "/api/checkout",
            json={"package_id": 1, "method": "qr"},
        )
        self.assertEqual(checkout.status_code, 201)
        payment = checkout.json["item"]
        self.assertEqual(payment["status"], "Đã thanh toán")
        self.assertFalse(any(
            card["id"] == payment["card_id"] for card in self.client.get("/api/cards").json["items"]
        ))

        booking = {
            "package_id": 1,
            "trainer_id": 1,
            "booking_date": (date.today() + timedelta(days=10)).isoformat(),
            "booking_time": "10:30",
        }
        response = self.client.post("/api/bookings", json=booking)
        self.assertEqual(response.status_code, 400)
        self.assertIn("nhân viên xác nhận", response.json["error"])

        self.client.post("/api/logout", json={})
        self.login("nhanvien@gym.vn")
        confirmed = self.client.put(f"/api/payments/{payment['id']}", json={})
        self.assertEqual(confirmed.status_code, 200)
        self.assertIsNotNone(confirmed.json["item"]["staff_id"])

        self.client.post("/api/logout", json={})
        self.login("hoivienmoi@gym.vn")
        card = next(
            card for card in self.client.get("/api/cards").json["items"]
            if card["id"] == payment["card_id"]
        )
        self.assertEqual(card["locked"], 0)
        response = self.client.post("/api/bookings", json=booking)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["item"]["package_name"], "Starter")

    def test_member_can_choose_one_of_multiple_active_packages_for_booking(self):
        self.login("nhanvien@gym.vn")
        today = date.today()
        card = self.client.post(
            "/api/cards",
            json={
                "member_id": 1,
                "package_id": 1,
                "issued_at": today.isoformat(),
                "expires_at": (today + timedelta(days=30)).isoformat(),
            },
        )
        self.assertEqual(card.status_code, 201)
        card_id = card.json["item"]["id"]

        self.client.post("/api/logout", json={})
        self.login("nguoitap@gym.vn")
        booking = {
            "package_id": 1,
            "trainer_id": 1,
            "booking_date": (today + timedelta(days=50)).isoformat(),
            "booking_time": "06:00",
        }
        unrelated_package = dict(booking, package_id=3)
        rejected = self.client.post("/api/bookings", json=unrelated_package)
        self.assertEqual(rejected.status_code, 400)

        created = self.client.post("/api/bookings", json=booking)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json["item"]["package_id"], 1)
        self.assertEqual(created.json["item"]["package_name"], "Starter")
        self.assertEqual(
            self.client.get("/api/bookings").json["items"][-1]["package_name"],
            "Starter",
        )
        self.client.put(
            f"/api/bookings/{created.json['item']['id']}",
            json={"status": "Đã hủy"},
        )

        self.client.post("/api/logout", json={})
        self.login("nhanvien@gym.vn")
        self.assertEqual(self.client.delete(f"/api/cards/{card_id}").status_code, 200)

    def test_staff_can_delete_cancelled_booking(self):
        self.login("nhanvien@gym.vn")
        booking_date = (date.today() + timedelta(days=10)).isoformat()
        created = self.client.post(
            "/api/bookings",
            json={
                "member_id": 1,
                "package_id": 2,
                "trainer_id": 1,
                "booking_date": booking_date,
                "booking_time": "07:30",
                "note": "Kiểm thử xóa lịch đã hủy",
            },
        )
        self.assertEqual(created.status_code, 201)
        booking_id = created.json["item"]["id"]
        cancelled = self.client.put(
            f"/api/bookings/{booking_id}",
            json={"status": "Đã hủy"},
        )
        self.assertEqual(cancelled.status_code, 200)

        deleted = self.client.delete(f"/api/bookings/{booking_id}")
        self.assertEqual(deleted.status_code, 200)
        self.assertNotIn(
            booking_id,
            [item["id"] for item in self.client.get("/api/bookings").json["items"]],
        )

