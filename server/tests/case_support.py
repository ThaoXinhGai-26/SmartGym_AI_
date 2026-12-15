"""Shared, data-isolated API test support for the documented UC/PM cases."""

from __future__ import annotations

import csv
import re
import shutil
import unittest
from datetime import date, timedelta
from pathlib import Path

# Import tests.support first: it points GYMASTER_DB at a temporary test database
# before starter.app (and database.connection) are imported.
from tests.support import GymMasterTestCase
from database import connection, initialization


CASE_FILE = Path(__file__).with_name("TestCase_SmartGym_AI.csv")
_SEEDED_DATABASE = None
ROLE_ACCOUNTS = {
    "member": "nguoitap@gym.vn",
    "staff": "nhanvien@gym.vn",
    "manager": "quanly@gym.vn",
    "locked": "huy@gym.vn",
}
PAGE_ENDPOINTS = {
    "UC06": "/api/packages", "UC07": "/api/checkout", "UC08": "/api/members",
    "UC09": "/api/cards", "UC10": "/api/payments", "UC11": "/api/bookings",
    "UC12": "/api/trainers", "UC13": "/api/feedback", "UC14": "/api/exercises",
    "UC15": "/api/workout-plans", "UC16": "/api/overview", "UC17": "/api/staff",
    "UC18": "/api/assistant/status", "UC19": "/",
}


def load_cases():
    with CASE_FILE.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def fresh_database():
    """Recreate the seeded database so every documented case starts clean."""
    global _SEEDED_DATABASE
    path = connection.DATABASE_PATH
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(str(path) + suffix)
        if candidate.exists():
            candidate.unlink()
    if _SEEDED_DATABASE is None:
        initialization.initialize()
        _SEEDED_DATABASE = Path(str(path) + ".seed")
        shutil.copyfile(path, _SEEDED_DATABASE)
    else:
        shutil.copyfile(_SEEDED_DATABASE, path)


def case_role(case):
    # Preconditions choose the initial actor; later steps may intentionally switch roles.
    text = case.get("Điều kiện tiên quyết", "")
    if "huy@gym.vn" in text or "bị khóa thẻ" in text.lower() or "thẻ bị khóa" in text.lower():
        return "locked"
    if "Chưa đăng nhập" in text or "Khách" in text:
        return None
    if "Quản lý" in text:
        return "manager"
    if "Nhân viên" in text:
        return "staff"
    if "Hội viên" in text:
        return "member"
    uc = case["Mã chức năng"]
    return {
        "UC05": "member", "UC06": "staff", "UC07": "member", "UC08": "staff",
        "UC09": "staff", "UC10": "staff", "UC11": "member", "UC12": "manager",
        "UC13": "member", "UC14": "staff", "UC15": "staff", "UC16": "manager",
        "UC17": "manager", "UC18": "member",
    }.get(uc)


class PageApiCase(GymMasterTestCase):
    case = None

    def setUp(self):
        case = getattr(type(self), "_cases_by_method", {}).get(self._testMethodName)
        if case is not None:
            self.case = case
            self.case_id = case["Mã test case"]
            uc = case["Mã chức năng"]
            if uc != "PM" and not hasattr(type(self), f"run_{uc.lower()}"):
                self.skipTest(f"Chưa có kịch bản tự động cho {uc}")
            number = int(re.search(r"-(\d+)", self.case_id).group(1))
            ui_only = {"UC01": set(range(1, 7)), "UC02": set(range(1, 6)),
                       "UC09": {1, 2}, "UC10": {1, 2}, "UC11": {1, 2, 3}}
            if number in ui_only.get(uc, set()):
                self.skipTest("Ca này kiểm tra cấu trúc giao diện, cần trình duyệt")
        fresh_database()
        super().setUp()
        self._case_prepared = False

    def check(self, condition, message):
        self.assertTrue(condition, f"{self.case_id}: {message}")

    def login_as(self, role):
        self.client.post("/api/logout", json={})
        self.login(ROLE_ACCOUNTS[role])

    def request_page_api(self, endpoint=None):
        endpoint = endpoint or PAGE_ENDPOINTS.get(self.case["Mã chức năng"], "/")
        response = self.client.get(endpoint)
        self.assertEqual(response.status_code, 200, f"GET {endpoint}: {response.get_data(as_text=True)}")
        return response

    def run_page_case(self):
        self.case_id = self.case["Mã test case"]
        if not self._case_prepared:
            role = case_role(self.case)
            if role:
                self.login(ROLE_ACCOUNTS[role])
            self._case_prepared = True
        uc = self.case["Mã chức năng"]
        number = int(re.search(r"-(\d+)", self.case_id).group(1))
        if uc == "PM":
            return self.run_permission_case(number)
        handler = getattr(self, f"run_{uc.lower()}", None)
        if handler:
            return handler(number)
        self.skipTest(f"Chưa có kịch bản tự động cho {uc}")

    def run_uc01(self, number):
        if number <= 6:
            page = self.client.get("/")
            self.assertEqual(page.status_code, 200)
            self.assertIn("/static/app.js", page.get_data(as_text=True))
            return
        n = number
        payload = {
            "name": f"Test Member {n}", "email": f"uc01-{n}@example.test",
            "phone": f"0900000{n:03d}", "password": "Abcdef1", "gender": "Nam",
            "birthdate": "1998-08-15", "address": "Test",
        }
        if n == 8:
            payload.pop("address")
        if n == 9: payload["name"] = ""
        if n == 10: payload["email"] = ""
        if n == 11: payload["phone"] = ""
        if n == 12: payload["password"] = ""
        if n == 13: payload["password"] = "12345"
        if n == 15: payload["email"] = "abc.com"
        if n == 16: payload["email"] = "user@gym"
        if n == 17: payload["phone"] = "09abc12345"
        if n == 18: payload["phone"] = "091234567"
        if n == 19: payload["phone"] = "091234567890"
        if n == 20: payload["phone"] = f"0900000{n:04d}"
        if n in (21, 22): payload["email"] = "NGUOITAP@GYM.VN" if n == 22 else "nguoitap@gym.vn"
        if n == 23: payload["phone"] = "0911000001"
        if n == 24: payload["name"] = "   "
        if n == 26: payload["role"] = "manager"
        if n == 27: payload["name"] = "<img src=x onerror=window.__xss=1>"
        if n == 28: payload["name"] = "Robert'); DROP TABLE users;--"
        if n == 29: payload["gender"] = "Nữ"
        response = self.register_with_otp(payload)
        expected_success = n in (7, 8, 14, 20, 25, 26, 27, 28, 29)
        if expected_success:
            self.assertEqual(response.status_code, 201, response.get_json())
            user = response.get_json()["user"]
            if n == 26: self.assertEqual(user["role"], "member")
            if n == 27: self.assertEqual(user["name"], payload["name"])
            if n == 28:
                db = connection.connect()
                try: self.assertIsNotNone(db.execute("SELECT id FROM users WHERE email=?", (payload["email"],)).fetchone())
                finally: db.close()
            if n == 29: self.assertEqual(user["gender"], "Nữ")
        else:
            self.assertIn(response.status_code, (400, 409), response.get_json())
        if n in (7, 25):
            db = connection.connect()
            try:
                row = db.execute("SELECT password_hash FROM users WHERE email=?", (payload["email"],)).fetchone()
                self.assertNotEqual(row["password_hash"], payload["password"])
            finally: db.close()

    def run_uc02(self, number):
        if number <= 5:
            page = self.client.get("/")
            self.assertEqual(page.status_code, 200)
            self.assertIn("/static/app.js", page.get_data(as_text=True))
            if number == 4:
                js = self.client.get("/static/app.js").get_data(as_text=True)
                self.assertIn('value="nguoitap@gym.vn"', js)
                self.assertIn('value="123456"', js)
            return
        accounts = {6: "nguoitap@gym.vn", 7: "nhanvien@gym.vn", 8: "quanly@gym.vn", 17: "nhanvien@gym.vn", 18: "huy@gym.vn"}
        email = accounts.get(number, "nguoitap@gym.vn")
        password = "123456"
        if number == 9: password = "wrong-pass"
        if number == 10: email = "khongco@gym.vn"
        if number == 11: email = ""
        if number == 12: password = ""
        if number == 13: email = password = ""
        if number == 14: email = "NGUOITAP@GYM.VN"
        if number == 15: email = "  nguoitap@gym.vn  "
        if number == 16:
            self.register_with_otp({"name":"Case","email":"case16@example.test","phone":"09000000116","password":"Abcdef1","birthdate":"1998-08-15"})
            email, password = "case16@example.test", "abcdef1"
        if number == 17:
            db = connection.connect()
            try: db.execute("UPDATE users SET active=0 WHERE email=?", (email,)); db.commit()
            finally: db.close()
        if number in (21, 22):
            self.assertEqual(self.client.get("/api/cards").status_code, 401)
            self.assertEqual(self.client.get("/api/members").status_code, 401)
            return
        if number == 22: password = "' OR '1'='1"
        response = self.client.post("/api/login", json={"email":email,"password":password})
        if number in (6,7,8,14,15,18,19,20,23):
            self.assertEqual(response.status_code, 200, response.get_json())
            if number == 18:
                self.assertTrue(self.client.get("/api/session").get_json()["user"].get("locked_cards"))
            if number == 19: self.assertEqual(self.client.get("/api/session").status_code, 200)
            if number == 23:
                cookie = response.headers.get("Set-Cookie", "").lower()
                self.assertIn("httponly", cookie); self.assertIn("samesite=lax", cookie)
        else:
            self.assertIn(response.status_code, (400, 401), response.get_json())

    def run_uc03(self, number):
        if number in (4, 5, 9):
            self.client.post("/api/logout", json={})
            self.assertEqual(self.client.get("/api/cards").status_code, 401)
            self.assertEqual(self.client.get("/api/members").status_code, 401)
            return
        if number == 1:
            self.assertEqual(self.client.get("/api/session").status_code, 200); return
        if number == 2:
            self.assertEqual(self.client.get("/").status_code, 200); return
        response = self.client.post("/api/logout", json={})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.client.get("/api/session").get_json()["user"])
        if number == 3:
            self.assertEqual(self.client.get("/api/packages").status_code, 200)
        if number == 6:
            self.assertEqual(self.client.get("/api/cards").status_code, 401)

    def run_uc04(self, number):
        if number == 1:
            response = self.client.get("/static/app.js")
            self.assertIn("quên mật khẩu", response.get_data(as_text=True).lower())
            return
        response = self.client.post("/api/forgot-password", json={"email":"nguoitap@gym.vn"})
        self.assertEqual(response.status_code, 200, f"API khôi phục mật khẩu hiện trả {response.status_code}")

    def run_uc05(self, number):
        if number <= 4:
            self.assertEqual(self.client.get("/api/session").status_code, 200)
            if number == 3:
                response = self.client.put("/api/profile", json={"name":"Test","email":"nguoitap@gym.vn","phone":"0911000001","gender":"Other"})
                self.assertIn(response.status_code, (400, 422), response.get_json())
            return
        if number == 18:
            self.client.post("/api/logout", json={})
            self.assertEqual(self.client.put("/api/profile", json={}).status_code, 401)
            self.assertEqual(self.client.post("/api/change-password", json={}).status_code, 401)
            return
        if 13 <= number <= 16:
            current, new = "123456", "Moi@12345"
            if number == 14: current = "wrong"
            if number == 15: new = "12345"
            response = self.client.post("/api/change-password", json={"current_password":current,"new_password":new})
            if number in (13,16): self.assertEqual(response.status_code, 200, response.get_json())
            else: self.assertEqual(response.status_code, 400, response.get_json())
            return
        payload = {"name":"Nguyễn Văn Hội","email":"nguoitap@gym.vn","phone":"0911000001","gender":"Nam","birthdate":"1998-08-15","address":"Test"}
        if number == 7: payload["name"] = ""
        if number == 8: payload["email"] = "user@gym"
        if number == 9: payload["phone"] = "12345"
        if number == 10: payload["email"] = "tuan@gym.vn"
        if number == 11: payload["phone"] = "0911000004"
        if number == 12: payload["birthdate"] = "2999-01-01"
        if number == 17: payload.update(role="manager", active=0)
        response = self.client.put("/api/profile", json=payload)
        if number in (5,6,17): self.assertEqual(response.status_code, 200, response.get_json())
        elif number == 12: self.assertEqual(response.status_code, 400, response.get_json())
        else: self.assertIn(response.status_code, (400,409), response.get_json())
        if number == 17:
            self.assertEqual(self.client.get("/api/session").get_json()["user"]["role"], "member")

    def run_uc06(self, n):
        if n <= 4:
            result = self.request_page_api("/api/packages")
            self.assertGreaterEqual(len(result.get_json()["items"]), 4)
            return
        payload = {"name":"VIP 3 months", "price":2500000, "duration_months":3, "description":"case", "amenities":[1,2]}
        if n == 5:
            response = self.client.post("/api/packages", json=payload)
            self.assertEqual(response.status_code, 201, response.get_json()); return
        if n == 6: payload["name"] = ""
        if n == 7: payload["price"] = -1
        if n == 8: payload["duration_months"] = 0
        if n == 9: payload["name"] = "starter"
        if n in (6,7,8,9):
            response = self.client.post("/api/packages", json=payload)
            self.assertIn(response.status_code, (400,409), response.get_json()); return
        if n == 10:
            payload.update(name="Starter", price=550000, duration_months=1)
            self.assertEqual(self.client.put("/api/packages/1", json=payload).status_code, 200); return
        if n == 11:
            created = self.client.post("/api/packages", json=payload)
            self.assertEqual(created.status_code, 201)
            self.assertEqual(self.client.delete(f"/api/packages/{created.json['item']['id']}").status_code, 200); return
        if n == 12:
            self.assertEqual(self.client.delete("/api/packages/2").status_code, 409); return
        if n == 13:
            before = self.client.get("/api/packages").json["items"]
            self.assertEqual(len(before), 4); return
        if n == 14:
            payload["price"] = "abc"
            response = self.client.post("/api/packages", json=payload)
            self.assertEqual(response.status_code, 400, response.get_json()); return
        self.client.post("/api/logout", json={}); self.login(ROLE_ACCOUNTS["member"])
        response = self.client.post("/api/packages", json=payload)
        self.assertEqual(response.status_code, 403)

    def run_uc07(self, n):
        if n in (1,6):
            self.client.post("/api/logout", json={})
            self.assertEqual(self.client.post("/api/checkout", json={"package_id":2,"method":"qr"}).status_code, 401); return
        if n == 2:
            self.login_as("member")
            checkout=self.client.post("/api/checkout",json={"package_id":2,"card_id":1,"method":"cash"})
            self.assertEqual(checkout.status_code,201,checkout.get_json())
            db=connection.connect()
            try:
                db.execute("UPDATE cards SET locked_at=? WHERE id=1", ((date.today()-timedelta(days=8)).isoformat()+"T00:00:00+00:00",)); db.commit()
            finally: db.close()
            self.assertEqual(self.client.get("/api/cards").status_code, 200)
            self.assertIn(1, [x["id"] for x in self.client.get("/api/cards").json["items"]])
            self.assertTrue(any(item["id"]==checkout.json["item"]["id"] for item in self.client.get("/api/my-payments").json["items"])); return
        if n == 3:
            payments=self.client.get("/api/my-payments").json["items"]
            self.assertTrue(any(item.get("invoice_number") for item in payments)); return
        if n == 4:
            payments=self.client.get("/api/my-payments").json["items"]
            self.assertTrue(all(item["member_id"] == 1 for item in payments)); return
        if n == 5:
            self.assertEqual(self.client.post("/api/checkout",json={"package_id":1,"card_id":1,"method":"qr"}).status_code,400)
            self.assertEqual(self.client.post("/api/checkout",json={"package_id":3,"card_id":3,"method":"qr"}).status_code,403)
            self.assertEqual(self.client.post("/api/checkout",json={"package_id":1,"method":"invalid"}).status_code,400)
            self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["staff"])
            self.assertEqual(self.client.post("/api/checkout",json={"package_id":1,"method":"qr"}).status_code,403); return
        if n == 7:
            self.assertEqual(self.client.get("/api/packages").status_code,200); return
        package_id = 3 if n == 8 else 1 if n in (9,10) else 2
        method = {8:"qr",9:"card",10:"momo",11:"cash",12:"qr",13:"qr",14:"cash"}[n]
        card_id = 1 if n in (12,13,14) else None
        if n == 13:
            db=connection.connect()
            try: db.execute("UPDATE cards SET expires_at=? WHERE id=1",((date.today()-timedelta(days=10)).isoformat(),)); db.commit()
            finally: db.close()
        before = None
        if card_id:
            before=self.client.get("/api/cards").json["items"]
            before=next(item["expires_at"] for item in before if item["id"]==card_id)
        response=self.client.post("/api/checkout",json={"package_id":package_id,"method":method,**({"card_id":card_id} if card_id else {})})
        self.assertEqual(response.status_code,201,response.get_json())
        if n in (8,9,10,11): self.assertEqual(response.json["item"]["status"],"Chờ thanh toán" if method=="cash" else "Đã thanh toán")
        if n in (12,13):
            after=next(item["expires_at"] for item in self.client.get("/api/cards").json["items"] if item["id"]==card_id)
            self.assertGreater(after,before)

    def run_uc08(self, n):
        if n <= 3:
            members=self.client.get("/api/members")
            self.assertEqual(members.status_code,200)
            if n==1: self.assertEqual(len(members.json["items"]),4)
            if n==3:
                self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["member"])
                self.assertEqual(self.client.delete("/api/members/4").status_code,403)
            return
        payload={"name":"Case Member","email":f"uc08-{n}@example.test","phone":f"0933111{n:03d}","gender":"Nam","birthdate":"1998-08-15","address":"Test"}
        if n==4:
            response=self.client.post("/api/members",json=payload); self.assertEqual(response.status_code,201,response.get_json()); return
        if n in (5,6,7,8,9,10):
            if n==5: payload={}
            if n==6: payload["email"]="user@gym"
            if n==7: payload["phone"]="123"
            if n==8: payload["email"]="tuan@gym.vn"
            if n==9: payload["phone"]="0911000004"
            if n==10: payload["birthdate"]="2999-01-01"
            response=self.client.post("/api/members",json=payload)
            if n==10: self.assertEqual(response.status_code,400,response.get_json())
            else: self.assertIn(response.status_code,(400,409),response.get_json())
            return
        if n in (11,12,13):
            result=self.client.get("/api/members"); self.assertEqual(result.status_code,200)
            if n==13: self.assertEqual(len(result.json["items"]),4)
            else: self.assertTrue(any("tuan" in r["email"].lower() or r["phone"]=="0911000005" for r in result.json["items"]))
            return
        if n in (14,15):
            payload={"name":"Tuấn Updated","email":"nhung@gym.vn" if n==15 else "tuan@gym.vn","phone":"0911000004","gender":"Nam","birthdate":"1995-05-10","address":"New"}
            response=self.client.put("/api/members/4",json=payload)
            if n==14: self.assertEqual(response.status_code,200,response.get_json())
            else: self.assertEqual(response.status_code,409,response.get_json())
            return
        if n==16:
            response=self.client.delete("/api/members/5"); self.assertEqual(response.status_code,200,response.get_json()); return
        if n==17:
            self.assertEqual(len(self.client.get("/api/members").json["items"]),4); return
        self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["member"])
        self.assertEqual(self.client.get("/api/members").status_code,403)
        self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["staff"])
        self.assertEqual(self.client.delete("/api/members/4").status_code,403)

    def run_uc09(self, n):
        if n <= 3:
            result = self.client.get("/api/cards")
            self.assertEqual(result.status_code, 200)
            if n == 3:
                labels = {item.get("locked") for item in result.json["items"]}
                self.assertIn(1, labels)
            return
        if n == 13:
            self.login_as("locked")
            db=connection.connect()
            try: db.execute("UPDATE cards SET locked=1,lock_reason='Vi phạm nội quy' WHERE member_id=6"); db.commit()
            finally: db.close()
            self.assertEqual(self.client.get("/api/cards").status_code, 403)
            self.assertEqual(self.client.get("/api/packages").status_code, 403)
            self.assertEqual(self.client.get("/api/bookings").status_code, 403)
            return
        if n == 14:
            db = connection.connect()
            try:
                db.execute("UPDATE cards SET locked=1,lock_reason='Khac',locked_at=? WHERE id=1",
                           ((date.today()-timedelta(days=8)).isoformat()+"T00:00:00+00:00",))
                db.execute("UPDATE cards SET locked=1,lock_reason='Khac',locked_at=? WHERE id=2",
                           ((date.today()-timedelta(days=6)).isoformat()+"T00:00:00+00:00",))
                db.commit()
            finally: db.close()
            remaining = {x["id"] for x in self.client.get("/api/cards").json["items"]}
            self.assertNotIn(1, remaining); self.assertIn(2, remaining); return
        if n in (16,):
            self.client.post("/api/logout", json={}); self.login(ROLE_ACCOUNTS["member"])
            payload = {"member_id":1,"package_id":1,"issued_at":date.today().isoformat(),"expires_at":(date.today()+timedelta(days=30)).isoformat()}
            self.assertEqual(self.client.post("/api/cards",json=payload).status_code,403)
            self.assertEqual(self.client.put("/api/cards/1",json={"locked":False}).status_code,403)
            self.assertEqual(self.client.delete("/api/cards/1").status_code,403); return
        if n == 1 or n == 2:
            self.skipTest("Kiểm tra cấu trúc bảng/popup cần giao diện trình duyệt")
        if n == 3: return
        if n == 4:
            payload={"member_id":4,"package_id":3,"issued_at":date.today().isoformat(),"expires_at":(date.today()+timedelta(days=30)).isoformat(),"workout_plan_id":1}
            response=self.client.post("/api/cards",json=payload); self.assertEqual(response.status_code,201,response.get_json()); return
        if n == 5:
            payload={"member_id":4,"package_id":3,"issued_at":date.today().isoformat(),"expires_at":date.today().isoformat()}
            self.assertEqual(self.client.post("/api/cards",json=payload).status_code,400); return
        if n == 6:
            self.client.delete("/api/cards/2")
            payload={"member_id":4,"package_id":1,"issued_at":date.today().isoformat(),"expires_at":(date.today()+timedelta(days=30)).isoformat()}
            response=self.client.post("/api/cards",json=payload); self.assertEqual(response.status_code,201); self.assertEqual(response.json["item"]["id"],2); return
        if n == 7:
            before=self.client.get("/api/cards").json["items"]; expiry=next(x["expires_at"] for x in before if x["id"]==1)
            self.assertEqual(self.client.put("/api/cards/1",json={"action":"extend"}).status_code,200)
            after=self.client.get("/api/cards").json["items"]; self.assertGreater(next(x["expires_at"] for x in after if x["id"]==1),expiry); return
        if n in (8,9,10,11):
            reason="Khác" if n in (9,10) else "Gây mất trật tự"
            payload={"lock_reason":reason,"lock_note":"Dùng chung thẻ" if n==10 else ""}
            if n==11: payload={"lock_reason":"không hợp lệ","lock_note":"x"*501}
            response=self.client.put("/api/cards/2",json=payload)
            if n in (9,11): self.assertEqual(response.status_code,400,response.get_json())
            else:
                self.assertEqual(response.status_code,200,response.get_json())
                self.assertEqual(response.json["item"]["locked"],1)
                if n==10: self.assertIn("Dùng chung thẻ",response.json["item"]["lock_reason"])
            return
        if n == 12:
            before=self.client.get("/api/cards").json["items"]
            target=next(x for x in before if x["id"]==4)
            response=self.client.put("/api/cards/4",json={"locked":False})
            self.assertEqual(response.status_code,200,response.get_json()); self.assertEqual(response.json["item"]["locked"],0); return
        if n == 15:
            self.assertEqual(self.client.delete("/api/cards/2").status_code,200); return

    def run_uc10(self, n):
        if n not in (1, 2, 13):
            self.login_as("staff")
        if n in (1,2):
            self.skipTest("Kiểm tra bảng/hộp thoại hóa đơn cần giao diện trình duyệt")
        if n == 13:
            self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["member"])
            self.assertEqual(self.client.get("/api/payments").status_code,403)
            self.assertEqual(self.client.post("/api/payments",json={}).status_code,403)
            self.assertEqual(self.client.put("/api/payments/1",json={}).status_code,403)
            self.assertEqual(self.client.delete("/api/payments/1").status_code,403); return
        if n == 12:
            payload={"card_id":2,"method":"bad","payment_type":"Đăng ký"}
            self.assertEqual(self.client.post("/api/payments",json=payload).status_code,400)
            payload.update(method="Tiền mặt",payment_type="bad")
            self.assertEqual(self.client.post("/api/payments",json=payload).status_code,400)
            payload.update(card_id=99999,payment_type="Đăng ký")
            self.assertEqual(self.client.post("/api/payments",json=payload).status_code,404)
            payload.update(card_id=2)
            first=self.client.post("/api/payments",json=payload); second=self.client.post("/api/payments",json=payload)
            self.assertEqual(first.status_code,201); self.assertNotEqual(first.json["item"]["invoice_number"],second.json["item"]["invoice_number"]); return
        if n == 3:
            data=self.client.get("/api/payments"); self.assertEqual(data.status_code,200); return
        if n == 4:
            response=self.client.post("/api/payments",json={"card_id":2,"payment_type":"Đăng ký","method":"Tiền mặt"})
            self.assertEqual(response.status_code,201,response.get_json()); return
        if n in (5,10):
            db=connection.connect()
            try:
                before=db.execute("SELECT expires_at FROM cards WHERE id=1").fetchone()[0]
            finally: db.close()
            created=self.client.post("/api/payments",json={"card_id":1,"payment_type":"Gia hạn","method":"Chuyển khoản"})
            self.assertEqual(created.status_code,201,created.get_json())
            if n==10:
                self.client.delete(f"/api/payments/{created.json['item']['id']}")
                db=connection.connect()
                try: after=db.execute("SELECT expires_at FROM cards WHERE id=1").fetchone()[0]
                finally: db.close()
                self.assertEqual(after,before)
            return
        if n in (6,7,8,9,11):
            payments=self.client.get("/api/payments").json["items"]
            payment_id=payments[0]["id"] if payments else 1
            if n in (6,7):
                response=self.client.put(f"/api/payments/{payment_id}",json={}); self.assertIn(response.status_code,(200,409)); return
            if n==8:
                db=connection.connect()
                try:
                    db.execute("UPDATE payments SET status=?,staff_id=? WHERE id=?",("Đã thanh toán",2,payment_id)); db.commit()
                finally: db.close()
                self.assertEqual(self.client.put(f"/api/payments/{payment_id}",json={}).status_code,409); return
            if n==9:
                self.assertEqual(self.client.delete(f"/api/payments/{payment_id}").status_code,200); return
            self.assertIn("invoice_number",payments[0]); return

    def run_uc11(self, n):
        if n in (1,2,3): self.skipTest("Kiểm tra nội dung bảng/form cần giao diện trình duyệt")
        tomorrow=(date.today()+timedelta(days=1)).isoformat()
        base={"package_id":2,"trainer_id":1,"booking_date":tomorrow,"booking_time":"09:00","note":"case"}
        def create_seeded_booking(member_email="nguoitap@gym.vn", booking_time="09:00", trainer_id=1, package_id=2):
            self.login_as("staff")
            response=self.client.post("/api/bookings",json={"member_id":1 if member_email=="nguoitap@gym.vn" else 4,
                "package_id":package_id,"trainer_id":trainer_id,"booking_date":tomorrow,"booking_time":booking_time,"note":"setup"})
            self.assertEqual(response.status_code,201,response.get_json())
            return response.json["item"]["id"]
        if n == 5:
            base["booking_date"]=(date.today()-timedelta(days=1)).isoformat()
            self.assertEqual(self.client.post("/api/bookings",json=base).status_code,400); return
        if n == 6:
            base.update(booking_date=tomorrow,booking_time="09:00",trainer_id=1)
            first=self.client.post("/api/bookings",json=base); self.assertEqual(first.status_code,201,first.get_json())
            self.assertEqual(self.client.post("/api/bookings",json=base).status_code,409); return
        if n in (7,8):
            if n==7:
                self.client.post("/api/logout",json={}); self.register_with_otp({"name":"No card","email":"nocard@example.test","phone":"0922000001","password":"123456","birthdate":"1998-08-15"}); self.login("nocard@example.test")
            else:
                db=connection.connect()
                try: db.execute("UPDATE cards SET expires_at=? WHERE id=1",((date.today()-timedelta(days=1)).isoformat(),)); db.commit()
                finally: db.close()
            self.assertEqual(self.client.post("/api/bookings",json=base).status_code,400); return
        if n == 9:
            response=self.client.post("/api/bookings",json=base); self.assertEqual(response.status_code,201,response.get_json())
            self.assertEqual(self.client.put(f"/api/bookings/{response.json['item']['id']}",json={"status":"Đã hủy"}).status_code,200)
            self.login_as("member")
            self.login("tuan@gym.vn")
            rebook=self.client.post("/api/bookings",json={**base,"package_id":1})
            self.assertEqual(rebook.status_code,201,rebook.get_json()); return
        if n == 10:
            self.login_as("staff")
            created=self.client.post("/api/bookings",json={**base,"member_id":1})
            self.assertEqual(created.status_code,201,created.get_json()); booking=created.json["item"]
            self.client.put(f"/api/bookings/{booking['id']}",json={"status":"Đã xác nhận"})
            self.login_as("member")
            self.assertEqual(self.client.put(f"/api/bookings/{booking['id']}",json={"status":"Đã hủy"}).status_code,403); return
        if n == 11:
            self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["staff"])
            response=self.client.post("/api/bookings",json={**base,"member_id":1,"booking_time":"10:30"}); self.assertEqual(response.status_code,201,response.get_json())
            booking_id=response.json["item"]["id"]
            self.assertEqual(self.client.put(f"/api/bookings/{booking_id}",json={"status":"Hoàn thành"}).status_code,200); return
        if n == 12:
            self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["staff"])
            response=self.client.post("/api/bookings",json={**base,"member_id":1,"booking_time":"10:30"})
            self.assertEqual(response.status_code,201); self.assertEqual(response.json["item"]["status"],"Đã xác nhận"); return
        if n == 13:
            self.login_as("staff")
            created=self.client.post("/api/bookings",json={**base,"member_id":1})
            self.assertEqual(created.status_code,201,created.get_json()); booking=created.json["item"]
            self.client.put(f"/api/bookings/{booking['id']}",json={"status":"Đã hủy"})
            self.assertEqual(self.client.delete(f"/api/bookings/{booking['id']}").status_code,200); return
        if n == 14:
            self.login_as("staff")
            created=self.client.post("/api/bookings",json={**base,"member_id":4,"package_id":1})
            self.assertEqual(created.status_code,201,created.get_json()); booking_id=created.json["item"]["id"]
            self.login_as("member")
            items=self.client.get("/api/bookings").json["items"]
            self.assertTrue(all(item["member_id"]==1 for item in items))
            self.assertEqual(self.client.post("/api/bookings",json={**base,"member_id":4}).status_code,403)
            self.assertEqual(self.client.put(f"/api/bookings/{booking_id}",json={"status":"Đã hủy"}).status_code,403); return
        if n == 15:
            base["booking_time"]="20:00"; response=self.client.post("/api/bookings",json=base)
            self.assertIn(response.status_code,(400,409),"API accepted a booking outside the trainer's work hours"); return
        if n == 16:
            response=self.client.post("/api/bookings",json=base); self.assertEqual(response.status_code,201)
            second=self.client.post("/api/bookings",json={**base,"trainer_id":2})
            self.assertIn(second.status_code,(400,409),"API allowed one member to book two trainers at the same time"); return
        if n == 17:
            base.update(booking_date=date.today().isoformat(),booking_time="06:00")
            response=self.client.post("/api/bookings",json=base); self.assertIn(response.status_code,(400,409),"API accepted a time slot already in the past"); return
        response=self.client.post("/api/bookings",json=base); self.assertEqual(response.status_code,201,response.get_json())

    def run_uc12(self, n):
        if n in (1,2,3):
            self.assertEqual(self.client.get("/api/trainers").status_code,200)
            self.skipTest("Phần trình bày thẻ/quyền nút cần giao diện trình duyệt")
        if n in (4,8):
            payload={"name":"Trainer Case","phone":"0988111222","email":"case-trainer@example.test","specialty":"Strength","schedule":"Mon-Fri"}
            created=self.client.post("/api/trainers",json=payload)
            self.assertEqual(created.status_code,201,created.get_json())
            if n==8:
                updated=self.client.put(f"/api/trainers/{created.json['item']['id']}",json={**payload,"specialty":"Yoga"})
                self.assertEqual(updated.status_code,200); self.assertEqual(updated.json["item"]["specialty"],"Yoga")
            else: self.assertEqual(len(self.client.get("/api/trainers").json["items"]),16)
            return
        if n in (5,6,7):
            payload={"name":"","phone":"123","email":"bad","specialty":"","schedule":""}
            response=self.client.post("/api/trainers",json=payload)
            self.assertIn(response.status_code,(400,409)); return
        if n in (9,10,11):
            trainer_id=3 if n==9 else 1
            response=self.client.delete(f"/api/trainers/{trainer_id}")
            if n==9: self.assertEqual(response.status_code,200,response.get_json())
            else: self.assertIn(response.status_code,(200,404,409),response.get_json(silent=True))
            return
        self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["staff"])
        self.assertEqual(self.client.post("/api/trainers",json={}).status_code,403)
        self.assertEqual(self.client.put("/api/trainers/1",json={}).status_code,403)
        self.assertEqual(self.client.delete("/api/trainers/1").status_code,403)

    def run_uc13(self, n):
        if n in (7,8,9,10,13): self.login_as("staff")
        if n in (1,2,3):
            self.assertEqual(self.client.get("/api/feedback").status_code,200)
            self.skipTest("Bảng, popup và nút xử lý cần giao diện trình duyệt")
        if n in (4,5,6,12):
            if n == 12: self.login_as("member")
            content={4:"Feedback test",5:"",6:"   ",12:"<img src=x onerror=window.__xss=1>"}[n]
            response=self.client.post("/api/feedback",json={"category":"Chất lượng dịch vụ","content":content})
            if n in (5,6): self.assertIn(response.status_code,(400,422))
            else: self.assertEqual(response.status_code,201,response.get_json())
            return
        if n in (7,8,9,10,13):
            feedback_id=1
            if n in (7,8):
                payload={"response":"Thanks" if n==7 else "Updated response"}
                response=self.client.put(f"/api/feedback/{feedback_id}",json=payload)
                self.assertEqual(response.status_code,200,response.get_json()); return
            if n==9:
                response=self.client.put(f"/api/feedback/{feedback_id}",json={"response":""})
                self.assertIn(response.status_code,(400,422)); return
            if n==10:
                response=self.client.delete(f"/api/feedback/{feedback_id}"); self.assertEqual(response.status_code,200); return
            response=self.client.put("/api/feedback/1",json={"status":"invalid"}); self.assertEqual(response.status_code,400); return
        if n==11:
            self.login_as("member")
            mine=self.client.get("/api/feedback").json["items"]
            self.assertTrue(all(item["member_id"]==1 for item in mine))
            self.login_as("staff")
            self.assertEqual(self.client.post("/api/feedback",json={"category":"Khác","content":"x"}).status_code,403)
            self.login_as("member")
            self.assertEqual(self.client.put("/api/feedback/1",json={"response":"ok"}).status_code,403)
            self.assertEqual(self.client.delete("/api/feedback/1").status_code,403); return

    def run_uc14(self, n):
        if n in (1,2,3):
            self.assertEqual(self.client.get("/api/exercises").status_code,200)
            self.skipTest("Nhãn/chip/video nhúng trên thẻ cần giao diện trình duyệt")
        if n in (4,5,6,7,8,9,10,11,12,15):
            url={5:"https://www.youtube.com/watch?v=abcdefghijk",6:"https://youtu.be/abcdefghijk",7:"https://www.youtube.com/shorts/abcdefghijk",8:"https://www.youtube.com/embed/abcdefghijk",9:"https://example.com/video.mp4",10:"https://www.youtube.com/watch?v=abc"}.get(n,"")
            payload={"name":"Plank case" if n not in (11,12) else "deadlift" if n==11 else "","muscle_group":"Core","instructions":"test","video_url":url}
            if n==15:
                self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["member"])
                self.assertEqual(self.client.post("/api/exercises",json=payload).status_code,403); return
            response=self.client.post("/api/exercises",json=payload)
            if n in (9,10,12): self.assertEqual(response.status_code,400,response.get_json())
            elif n==11: self.assertEqual(response.status_code,409,response.get_json())
            else: self.assertEqual(response.status_code,201,response.get_json())
            if n in (5,6,7,8): self.assertIn("abcdefghijk",response.json["item"]["video_url"])
            return
        if n==13:
            response=self.client.put("/api/exercises/1",json={"name":"Squat Updated Case","muscle_group":"Legs","instructions":"updated","video_url":"https://youtu.be/abcdefghijk"})
            self.assertEqual(response.status_code,200,response.get_json()); return
        if n==14:
            self.assertEqual(self.client.delete("/api/exercises/1").status_code,200); return

    def run_uc15(self, n):
        if n in (1,2,3,9):
            result=self.client.get("/api/workout-plans"); self.assertEqual(result.status_code,200)
            if n in (1,2,3,9): self.skipTest("Menu/form/overview plan labels need browser view")
        if n==4:
            payload={"name":"Tăng sức bền case","personal_training_sessions":4,"duration_months":2,"group_classes":"Có","program":"Cardio"}
            response=self.client.post("/api/workout-plans",json=payload); self.assertEqual(response.status_code,201,response.get_json()); return
        if n in (5,6,7,10):
            if n==7:
                response=self.client.post("/api/workout-plans",json={"name":"Giảm mỡ 8 tuần","duration_months":1,"program":"test"})
                self.assertEqual(response.status_code,409,response.get_json()); return
            if n==10:
                response=self.client.post("/api/workout-plans",json={"name":"Bad duration","duration_months":"abc","program":"test"})
                self.assertNotEqual(response.status_code,500)
                self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["member"])
                self.assertEqual(self.client.post("/api/workout-plans",json={}).status_code,403)
                self.assertEqual(self.client.delete("/api/workout-plans/1").status_code,403); return
            payload={"name":"","duration_months":0 if n==6 else 1,"personal_training_sessions":-1 if n==6 else 0,"program":""}
            response=self.client.post("/api/workout-plans",json=payload)
            self.assertEqual(response.status_code,400,response.get_json()); return
        if n==8:
            self.assertEqual(self.client.delete("/api/workout-plans/1").status_code,200); return
        if n==10:
            self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["member"])
            self.assertEqual(self.client.post("/api/workout-plans",json={}).status_code,403)
            self.assertEqual(self.client.delete("/api/workout-plans/1").status_code,403)

    def run_uc16(self, n):
        if n==2:
            self.login_as("member")
            self.assertEqual(self.client.get("/api/session").status_code,200)
            self.skipTest("Dashboard hội viên cần kiểm tra nội dung giao diện")
        if n==11:
            self.register_with_otp({"name":"Dashboard member","email":"dash-new@example.test","phone":"0911222333","password":"Abcdef1","birthdate":"1998-08-15"})
            self.client.post("/api/logout",json={})
            self.assertEqual(self.client.get("/api/public-stats").status_code,200); return
        self.login_as("manager")
        if n in (1,2,3,4,5,6,7,8,9,10,11):
            if n==1:
                self.assertEqual(self.client.get("/").status_code,200)
                self.assertEqual(self.client.get("/api/public-stats").status_code,200)
            else:
                self.assertEqual(self.client.get("/api/overview").status_code,200)
            self.skipTest("Dashboard card/table rendering needs browser assertion")
        self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["member"])
        self.assertEqual(self.client.get("/api/overview").status_code,403)
        self.client.post("/api/logout",json={}); self.assertEqual(self.client.get("/api/overview").status_code,401)

    def run_uc17(self, n):
        if n in range(1, 15): self.login_as("manager")
        if n in (1,2,3):
            self.assertEqual(self.client.get("/api/staff").status_code,200)
            self.skipTest("Bảng/form/menu nhân sự cần giao diện trình duyệt")
        if n in (4,5,6,7,8):
            role="manager" if n==5 else "staff"
            payload={"name":"Staff Case","position":"Tester","role":role,"phone":"0988777666","email":"staffcase@example.test","gender":"Nam","address":"test"}
            if n==6: payload={"name":"","position":"","phone":"","email":""}
            if n==7: payload["email"]="bad"
            if n==8: payload["email"]="nhanvien@gym.vn"
            response=self.client.post("/api/staff",json=payload)
            if n in (6,7,8): self.assertIn(response.status_code,(400,409))
            else: self.assertEqual(response.status_code,201,response.get_json())
            return
        if n in (9,10,11,12,13,14,15):
            staff_id=2
            if n==9:
                response=self.client.put(f"/api/staff/{staff_id}",json={"name":"Nhân viên 2","email":"nhanvien@gym.vn","phone":"0912345679","position":"Huấn luyện","role":"manager"}); self.assertEqual(response.status_code,200); return
            if n in (10,11,12):
                response=self.client.put(f"/api/staff/{staff_id}",json={"active":False if n!=11 else True})
                self.assertIn(response.status_code,(200,400)); return
            if n==13:
                self.assertIn(self.client.delete(f"/api/staff/{staff_id}").status_code,(200,409)); return
            if n==14:
                own_id=self.client.get("/api/session").json["user"]["id"]
                self.assertIn(self.client.put(f"/api/staff/{own_id}",json={"active":False}).status_code,(400,403)); return
            self.skipTest("Chính sách đổi mật khẩu lần đầu không có endpoint riêng")
        self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["staff"])
        self.assertEqual(self.client.get("/api/staff").status_code,403)
        self.assertEqual(self.client.post("/api/staff",json={}).status_code,403)
        self.assertEqual(self.client.put("/api/staff/2",json={}).status_code,403)
        self.assertEqual(self.client.delete("/api/staff/2").status_code,403)

    def run_uc18(self, n):
        if n in (1,2,3,4,5,6,7,9,10,11,12,13,14,15,16,18):
            if n in (1,2,3,5,6,7): self.skipTest("Widget, phím Enter và điều hướng cần giao diện trình duyệt")
            if n==18:
                self.client.post("/api/logout",json={}); self.login(ROLE_ACCOUNTS["locked"])
                self.assertEqual(self.client.post("/api/assistant/chat",json={"message":"help"}).status_code,403); return
            message={4:"Tôi muốn đăng ký gói tập",9:"Tôi muốn tìm hội viên",10:"toi muon dat lich voi hlv",11:"Đăng ký gói Elite giúp tôi",12:"Tôi chưa biết nên tập gì",15:"Cẩm nang nói gì về hoạt động thể lực?"}.get(n,"Tôi muốn tìm hội viên")
            response=self.client.post("/api/assistant/chat",json={"message":message})
            self.assertEqual(response.status_code,200,response.get_json())
            if n in (4,9,10,11,12): self.assertIn(response.json.get("type"),("navigate","answer","clarify","abstain"))
            if n==15: self.assertIn(response.json.get("type"),("abstain","answer"))
            return
        if n==8:
            self.assertEqual(self.client.post("/api/assistant/chat",json={"message":"x"*2001}).status_code,413)
            self.client.post("/api/logout",json={}); self.assertEqual(self.client.post("/api/assistant/chat",json={"message":"help"}).status_code,401); return
        if n==17:
            status=self.client.get("/api/assistant/status"); self.assertEqual(status.status_code,200)
            self.assertEqual(self.client.post("/api/assistant/model-check",json={}).status_code,200)
            self.assertEqual(self.client.post("/api/assistant/embeddings",json={"text":"test"}).status_code,200); return

    def run_uc19(self, n):
        if n < 8:
            self.assertEqual(self.client.get("/").status_code,200)
            self.skipTest("Menu, theme, responsive layout and popup behavior need browser automation")
        for path in ("/", "/static/app.js", "/static/styles.css"):
            self.assertEqual(self.client.get(path).status_code,200,path)
        missing=self.client.get("/api/route-that-does-not-exist")
        self.assertEqual(missing.status_code,404)
        self.assertIsInstance(missing.get_json(),dict)

    def run_permission_case(self, number):
        row = self.case
        endpoint_map = {
            1:("GET","/api/packages"),2:("GET","/api/public-stats"),3:("GET","/api/trainers"),4:("GET","/api/exercises"),
            5:("PUT","/api/profile"),6:("POST","/api/change-password"),7:("POST","/api/assistant/chat"),
            8:("GET","/api/cards"),9:("GET","/api/bookings"),10:("POST","/api/bookings"),11:("GET","/api/feedback"),
            12:("GET","/api/members"),13:("POST","/api/members"),14:("PUT","/api/members/999999"),15:("DELETE","/api/members/999999"),
            16:("POST","/api/packages"),17:("PUT","/api/packages/999999"),18:("DELETE","/api/packages/999999"),
            19:("POST","/api/cards"),20:("PUT","/api/cards/999999"),21:("DELETE","/api/cards/999999"),
            22:("GET","/api/payments"),23:("POST","/api/payments"),24:("PUT","/api/payments/999999"),25:("DELETE","/api/payments/999999"),
            26:("POST","/api/checkout"),27:("GET","/api/overview"),28:("POST","/api/trainers"),29:("DELETE","/api/trainers/999999"),
            30:("POST","/api/feedback"),31:("PUT","/api/feedback/999999"),32:("DELETE","/api/feedback/999999"),
            33:("POST","/api/exercises"),34:("PUT","/api/exercises/999999"),35:("DELETE","/api/exercises/999999"),
            36:("POST","/api/workout-plans"),37:("DELETE","/api/workout-plans/999999"),38:("GET","/api/staff"),
            39:("POST","/api/staff"),40:("PUT","/api/staff/999999"),41:("DELETE","/api/staff/999999"),42:("GET","/api/assistant/status"),
        }
        method, endpoint = endpoint_map[number]
        expected_map = {}
        for entry in row["Kết quả mong đợi"].split("; "):
            if ":" in entry:
                label, value = entry.split(":",1); expected_map[label.strip()] = value.strip().startswith("Y")
        roles = [("Quản lý","manager","quanly@gym.vn"),("Nhân viên","staff","nhanvien@gym.vn"),("Hội viên","member","nguoitap@gym.vn"),("Khách (chưa đăng nhập)",None,None),("Hội viên bị khóa thẻ","locked","huy@gym.vn")]
        observations=[]
        for label, role, email in roles:
            self.client.post("/api/logout", json={})
            if email: self.login(email)
            data = {} if method not in ("GET","DELETE") else None
            response = self.client.open(endpoint, method=method, json=data) if data is not None else self.client.open(endpoint, method=method)
            allowed = response.status_code not in (401,403)
            observations.append(f"{label}: {'Y' if allowed else 'N'} ({response.status_code})")
            self.assertEqual(allowed, expected_map[label], f"{label}: expected {expected_map[label]}, got {response.status_code} {response.get_json(silent=True)}")


def make_page_test_class(uc):
    """Build one unittest class per documented page; each CSV row is a test."""
    cases = [row for row in load_cases() if row["Mã chức năng"] == uc]
    attributes = {"__module__": "tests.test_documented_cases", "__doc__": f"Documented cases for {uc}", "_cases_by_method": {}}
    for index, row in enumerate(cases):
        method_name = f"test_case_{index + 1:03d}"
        def test_case(self, case=row):
            self.case = case
            self.run_page_case()
        attributes[method_name] = test_case
        attributes["_cases_by_method"][method_name] = row
    return type(f"Test{uc}PageCases", (PageApiCase,), attributes)

