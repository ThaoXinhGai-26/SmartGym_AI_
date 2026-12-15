from tests.support import GymMasterTestCase

class PaymentsAndFeedbackApiTests(GymMasterTestCase):

    def test_member_cannot_send_feedback_about_unregistered_package(self):
        self.login("nguoitap@gym.vn")
        rejected = self.client.post(
            "/api/feedback",
            json={
                "package_id": 1,
                "category": "Gói tập",
                "content": "Phản hồi gói chưa đăng ký",
            },
        )
        self.assertEqual(rejected.status_code, 400)
        self.assertIn("gói tập đã đăng ký", rejected.json["error"])

        accepted = self.client.post(
            "/api/feedback",
            json={
                "package_id": 2,
                "category": "Gói tập",
                "content": "Phản hồi gói đã đăng ký",
            },
        )
        self.assertEqual(accepted.status_code, 201)

    def test_feedback_response_is_visible_to_member(self):
        self.login("nguoitap@gym.vn")
        created = self.client.post(
            "/api/feedback",
            json={"category": "Khác", "content": "Góp ý kiểm thử"},
        )
        self.assertEqual(created.status_code, 201)
        feedback_id = created.json["item"]["id"]

        self.client.post("/api/logout", json={})
        self.login("nhanvien@gym.vn")
        response_text = "Cảm ơn bạn đã gửi góp ý. GymMaster đã xử lý vấn đề."
        updated = self.client.put(
            f"/api/feedback/{feedback_id}",
            json={"response": response_text},
        )
        self.assertEqual(updated.status_code, 200)

        self.client.post("/api/logout", json={})
        self.login("nguoitap@gym.vn")
        member_feedback = self.client.get("/api/feedback").json["items"]
        item = next(feedback for feedback in member_feedback if feedback["id"] == feedback_id)
        self.assertEqual(item["status"], "Đã xử lý")
        self.assertEqual(item["response"], response_text)

    def test_member_checkout_is_persisted_and_only_visible_to_owner(self):
        self.login("nguoitap@gym.vn")
        response = self.client.post(
            "/api/checkout",
            json={"package_id": 1, "method": "cash"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["item"]["status"], "Chờ thanh toán")
        cards = self.client.get("/api/cards")
        self.assertEqual(cards.status_code, 200)
        self.assertFalse(any(card["package_id"] == 1 for card in cards.json["items"]))
        payments = self.client.get("/api/my-payments")
        self.assertEqual(payments.status_code, 200)
        self.assertEqual(payments.json["items"][0]["status"], "Chờ thanh toán")

