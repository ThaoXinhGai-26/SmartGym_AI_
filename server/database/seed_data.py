import json
import sqlite3
from datetime import date, timedelta

from werkzeug.security import generate_password_hash


def seed_demo_data(db: sqlite3.Connection) -> None:
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
        return

    today = date.today()
    users = [
        ("Nguyễn Văn Hội", "nguoitap@gym.vn", "0911000001", "member", "Nam", "1995-05-10", "Hưng Yên", ""),
        ("Trần Thùy Linh", "nhanvien@gym.vn", "0911000002", "staff", "Nữ", "1995-05-10", "Hưng Yên", "Lễ tân"),
        ("Vũ Thị Thảo", "quanly@gym.vn", "0911000003", "manager", "Nữ", "1995-05-10", "Hưng Yên", "Quản lý"),
        ("Lê Minh Tuấn", "tuan@gym.vn", "0911000004", "member", "Nam", "1995-05-10", "Hưng Yên", ""),
        ("Phạm Hồng Nhung", "nhung@gym.vn", "0911000005", "member", "Nữ", "1995-05-10", "Hưng Yên", ""),
        ("Đỗ Quang Huy", "huy@gym.vn", "0911000006", "member", "Nam", "1995-05-10", "Hưng Yên", ""),
        ("Hoàng Gia Bảo", "bao@gym.vn", "0911000007", "staff", "Nam", "1995-05-10", "Hà Nội", "Lễ tân"),
    ]
    user_ids = {}
    for name, email, phone, role, gender, birthdate, address, position in users:
        cursor = db.execute(
            """INSERT INTO users
               (name,email,phone,password_hash,role,gender,birthdate,address,position)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (name, email, phone, generate_password_hash("123456"), role, gender, birthdate, address, position),
        )
        user_ids[email] = cursor.lastrowid

    packages = [
        ("Starter", 499000, 1, "Truy cập 24/7, Tư vấn dinh dưỡng, Wi-Fi miễn phí", [0, 1, 3]),
        ("Pro", 999000, 1, "Mọi tính năng Starter, 4 buổi với HLV cá nhân, Tất cả lớp học, Khăn tắm", [0, 1, 3, 4, 5, 7]),
        ("Elite", 1999000, 1, "Mọi tính năng Pro, HLV 1-kèm-1 (8 buổi), Khu vực VIP, Xông hơi & Bồn tắm", [0, 1, 2, 3, 4, 5, 6, 7, 8]),
        ("Gia đình", 2499000, 1, "Cho 2 người lớn & 1 trẻ em, Mọi tính năng Pro, Ưu đãi đăng ký nhóm", [0, 1, 3, 4, 5, 7]),
    ]
    package_ids = []
    for name, price, duration, description, amenities in packages:
        cursor = db.execute(
            "INSERT INTO packages (name,price,duration_months,description,amenities) VALUES (?,?,?,?,?)",
            (name, price, duration, description, json.dumps(amenities)),
        )
        package_ids.append(cursor.lastrowid)

    workouts = [
        ("Giảm mỡ 8 tuần", 8, "Có", 2, "Ngày 1: Cardio nhẹ\nNgày 2: Tập ngực & Vai\nNgày 3: Nghỉ"),
        ("Tăng cơ cơ bản", 12, "Không", 3, "Ngày 1: Ngực – Tay sau\nNgày 2: Lưng – Tay trước\nNgày 3: Chân – Vai"),
    ]
    workout_ids = []
    for workout in workouts:
        workout_ids.append(db.execute(
            """INSERT INTO workout_plans
               (name,personal_training_sessions,group_classes,duration_months,program)
               VALUES (?,?,?,?,?)""",
            workout,
        ).lastrowid)

    card_specs = [
        (user_ids["nguoitap@gym.vn"], package_ids[1], today - timedelta(days=2), 0, workout_ids[0]),
        (user_ids["tuan@gym.vn"], package_ids[0], today - timedelta(days=5), 0, None),
        (user_ids["nhung@gym.vn"], package_ids[2], today - timedelta(days=3), 0, workout_ids[1]),
        (user_ids["huy@gym.vn"], package_ids[0], today - timedelta(days=3), 1, None),
    ]
    card_ids = []
    for member_id, package_id, issued, locked, workout_id in card_specs:
        duration = db.execute("SELECT duration_months FROM packages WHERE id=?", (package_id,)).fetchone()[0]
        cursor = db.execute(
            """INSERT INTO cards
               (member_id,package_id,staff_id,workout_plan_id,issued_at,expires_at,locked)
               VALUES (?,?,?,?,?,?,?)""",
            (member_id, package_id, user_ids["nhanvien@gym.vn"], workout_id,
             issued.isoformat(), (issued + timedelta(days=30 * duration)).isoformat(), locked),
        )
        card_ids.append(cursor.lastrowid)

    for index, card_id in enumerate(card_ids):
        db.execute(
            """INSERT INTO payments
               (card_id,staff_id,paid_at,amount,method,status,payment_type,invoice_number)
               VALUES (?,?,?,?,?,?,?,?)""",
            (card_id, user_ids["nhanvien@gym.vn"], (today - timedelta(days=15 - index)).isoformat(),
             db.execute("SELECT price FROM packages WHERE id=(SELECT package_id FROM cards WHERE id=?)",
                        (card_id,)).fetchone()[0],
             ("Tiền mặt", "Chuyển khoản", "Thẻ")[index % 3], "Đã thanh toán",
             "Đăng ký", "HD-SEED-%03d" % (index + 1)),
        )

    trainers = [
        ("Nguyễn Đức Mạnh", "0988000001", "manh@gym.vn", "Tăng cơ, Powerlifting", "Sáng 6h-12h"),
        ("Trần Ngọc Anh", "0988000002", "anh@gym.vn", "Yoga, Giảm cân", "Chiều 13h-21h"),
        ("Lê Hải Đăng", "0988000003", "dang@gym.vn", "Cardio, HIIT", "Cả ngày 6h-21h"),
    ]
    for trainer in trainers:
        db.execute(
            "INSERT INTO trainers (name,phone,email,specialty,schedule) VALUES (?,?,?,?,?)",
            trainer,
        )

    db.execute(
        """INSERT INTO feedback (member_id,package_id,created_at,category,content,status)
           VALUES (?,?,?,?,?,?)""",
        (user_ids["nguoitap@gym.vn"], package_ids[1], today.isoformat(),
         "Thiết bị hỏng", "Máy chạy bộ số 3 bị kêu to khi chạy.", "Chưa phản hồi"),
    )
    exercise_rows = [
        ("Ngồi dậy 3/4", "Bụng", ""), ("Nghiêng người 45°", "Bụng", ""),
        ("Xe đạp trên không", "Bụng", ""), ("Kéo xà đơn", "Lưng", ""),
        ("Deadlift", "Lưng", ""), ("Chạy bộ", "Tim mạch", ""),
        ("Đạp xe tại chỗ", "Tim mạch", ""), ("Đẩy ngực với tạ đòn", "Ngực", ""),
        ("Hít đất", "Ngực", ""), ("Squat", "Cẳng chân", ""),
        ("Đẩy vai với tạ đơn", "Vai", ""), ("Cuốn tạ đơn bắp tay", "Bắp tay", ""),
    ]
    db.executemany(
        "INSERT INTO exercises (name,muscle_group,instructions) VALUES (?,?,?)",
        exercise_rows,
    )
