from tests.support import GymMasterTestCase


class TrainersAndWorkoutPlansApiTests(GymMasterTestCase):
    def test_member_cannot_manage_trainers_or_workout_plans(self):
        self.login("nguoitap@gym.vn")
        self.assertEqual(
            self.client.post(
                "/api/trainers",
                json={
                    "name": "HLV thử",
                    "phone": "0911222333",
                    "email": "coach-test@gym.vn",
                    "specialty": "Sức mạnh",
                    "schedule": "Thứ 2-6: 08:00-17:00",
                },
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/api/workout-plans",
                json={"name": "Kế hoạch thử", "duration_months": 1, "program": "Tập thử"},
            ).status_code,
            403,
        )

    def test_manager_can_create_update_and_delete_trainer(self):
        self.login("quanly@gym.vn")
        created = self.client.post(
            "/api/trainers",
            json={
                "name": "HLV kiểm thử",
                "phone": "0911222334",
                "email": "coach-crud@gym.vn",
                "specialty": "Sức mạnh",
                "schedule": "Thứ 2-6: 08:00-17:00",
            },
        )
        self.assertEqual(created.status_code, 201)
        trainer_id = created.json["item"]["id"]

        updated = self.client.put(
            f"/api/trainers/{trainer_id}",
            json={
                "name": "HLV đã cập nhật",
                "phone": "0911222334",
                "email": "coach-crud@gym.vn",
                "specialty": "Cardio",
                "schedule": "Thứ 2-6: 08:00-17:00",
            },
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json["item"]["specialty"], "Cardio")

        deleted = self.client.delete(f"/api/trainers/{trainer_id}")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(
            self.client.delete(f"/api/trainers/{trainer_id}").status_code,
            404,
        )

    def test_workout_plan_rejects_invalid_duration_and_pt_sessions(self):
        self.login("nhanvien@gym.vn")
        for duration, sessions in ((0, 0), (1, -1)):
            with self.subTest(duration=duration, sessions=sessions):
                response = self.client.post(
                    "/api/workout-plans",
                    json={
                        "name": "Kế hoạch không hợp lệ",
                        "duration_months": duration,
                        "personal_training_sessions": sessions,
                        "program": "Nội dung thử",
                    },
                )
                self.assertEqual(response.status_code, 400)

    def test_staff_can_create_and_delete_workout_plan(self):
        self.login("nhanvien@gym.vn")
        created = self.client.post(
            "/api/workout-plans",
            json={
                "name": "Kế hoạch kiểm thử",
                "duration_months": 3,
                "personal_training_sessions": 2,
                "group_classes": "Yoga",
                "program": "Tuần 1: Làm quen",
            },
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json["item"]["personal_training_sessions"], 2)
        plan_id = created.json["item"]["id"]

        deleted = self.client.delete(f"/api/workout-plans/{plan_id}")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(
            self.client.delete(f"/api/workout-plans/{plan_id}").status_code,
            404,
        )
