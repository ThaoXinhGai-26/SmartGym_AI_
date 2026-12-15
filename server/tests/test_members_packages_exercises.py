from tests.support import GymMasterTestCase
from datetime import date, timedelta

class MembersPackagesAndExercisesApiTests(GymMasterTestCase):

    def test_member_rejects_future_birthdate(self):
        self.login("nhanvien@gym.vn")
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        response = self.client.post(
            "/api/members",
            json={
                "name": "Hội viên tương lai",
                "email": "future-member@gym.vn",
                "phone": "0911888888",
                "birthdate": tomorrow,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Ngày sinh không được", response.json["error"])

    def test_member_rejects_birthdate_under_thirteen(self):
        self.login("nhanvien@gym.vn")
        underage = date.today().replace(year=date.today().year - 12).isoformat()
        response = self.client.post(
            "/api/members",
            json={
                "name": "Hội viên chưa đủ tuổi",
                "email": "underage-member@gym.vn",
                "phone": "0911888887",
                "birthdate": underage,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("13 tuổi", response.json["error"])

        updated = self.client.put(
            "/api/members/1",
            json={
                "name": "Hội viên chưa đủ tuổi",
                "email": "nguoitap@gym.vn",
                "phone": "0911000001",
                "birthdate": underage,
            },
        )
        self.assertEqual(updated.status_code, 400)
        self.assertIn("13 tuổi", updated.json["error"])

    def test_staff_can_create_a_member(self):
        self.login("nhanvien@gym.vn")
        response = self.client.post(
            "/api/members",
            json={
                "name": "Hội viên thử nghiệm",
                "email": "new-member@gym.vn",
                "phone": "0911999999",
                "gender": "Nam",
                "birthdate": "2000-01-01",
                "address": "Hưng Yên",
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["item"]["name"], "Hội viên thử nghiệm")

    def test_member_api_rejects_unrecognized_gender(self):
        self.login("nhanvien@gym.vn")
        response = self.client.post(
            "/api/members",
            json={
                "name": "Hội viên giới tính không hợp lệ",
                "email": "invalid-gender@gym.vn",
                "phone": "0911888886",
                "birthdate": "1995-05-10",
                "gender": "abc",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Giới tính không hợp lệ", response.json["error"])

    def test_manager_can_save_package_amenities(self):
        self.login("quanly@gym.vn")
        response = self.client.post(
            "/api/packages",
            json={
                "name": "Gói kiểm thử",
                "price": 250000,
                "duration_months": 2,
                "description": "Kiểm thử API",
                "amenities": [0, 6],
            },
        )
        self.assertEqual(response.status_code, 201)
        package_id = response.json["item"]["id"]
        self.assertEqual(response.json["item"]["amenities"], [0, 6])
        updated = self.client.put(
            f"/api/packages/{package_id}",
            json={
                "name": "Gói kiểm thử",
                "price": 300000,
                "duration_months": 2,
                "description": "Đã cập nhật",
                "amenities": [1, 4],
            },
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json["item"]["amenities"], [1, 4])

    def test_staff_can_add_youtube_video_to_exercise(self):
        self.login("nhanvien@gym.vn")
        created = self.client.post(
            "/api/exercises",
            json={
                "name": "Bài tập có video",
                "muscle_group": "Bụng",
                "video_url": "https://youtu.be/abcdefghijk",
            },
        )
        self.assertEqual(created.status_code, 201)
        exercise_id = created.json["item"]["id"]
        self.assertEqual(created.json["item"]["video_url"], "https://www.youtube.com/watch?v=abcdefghijk")

        updated = self.client.put(
            f"/api/exercises/{exercise_id}",
            json={
                "name": "Bài tập có video",
                "muscle_group": "Bụng",
                "video_url": "https://www.youtube.com/shorts/abcdefghijk",
            },
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json["item"]["video_url"], "https://www.youtube.com/watch?v=abcdefghijk")
        exercises = self.client.get("/api/exercises")
        saved = next(item for item in exercises.json["items"] if item["id"] == exercise_id)
        self.assertEqual(saved["video_url"], "https://www.youtube.com/watch?v=abcdefghijk")

    def test_exercise_rejects_non_youtube_video_url(self):
        self.login("quanly@gym.vn")
        response = self.client.post(
            "/api/exercises",
            json={
                "name": "Video không hợp lệ",
                "muscle_group": "Bụng",
                "video_url": "https://example.com/video",
            },
        )
        self.assertEqual(response.status_code, 400)

