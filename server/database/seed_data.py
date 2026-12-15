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
        ("Cardio Burn", 699000, 1, "Tập tim mạch toàn diện, Chương trình đốt mỡ, Hỗ trợ soát chỉ số", [0, 1, 3, 4, 5]),
        ("Yoga Balance", 799000, 1, "Yoga nhiều cấp độ, Tăng dẻo dai, Hỗ trợ thư giãn và thở", [0, 1, 3, 7]),
        ("Athlete", 2999000, 3, "Chương trình chuyên sâu 3 tháng, 12 buổi HLV cá nhân, Theo dõi tiến độ định kỳ", [0, 1, 2, 3, 4, 5, 6, 7, 8]),
        ("Strength Pro", 1599000, 2, "Theo đà sức mạnh, Powerlifting và thể hình, 8 buổi luyện cùng HLV", [0, 1, 3, 5, 6, 7]),
        ("Yoga Giảm cân", 1199000, 2, "Yoga kết hợp dinh dưỡng, 6 buổi tăng dẻo dai và giảm cân", [0, 1, 3, 4, 7]),
        ("HIIT Cardio Max", 1499000, 2, "Hiit cường độ cao, Chạy bộ và Cardio, 8 buổi theo sát tiến độ", [0, 1, 3, 4, 5, 7]),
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
        ("Vũ Diễm Quỳnh", "0976183305", "diemquynh140217@gmail.com", "Fitness và Cardio", "Sáng 6h-8h30"),
        ("Nguyễn Minh Khôi", "0988000005", "khoi@gym.vn", "Thể hình, Bodybuilding", "Tối 17h-21h"),
        ("Phạm Quốc Bảo", "0988000011", "baoq@gym.vn", "Powerlifting", "Sáng 6h-11h"),
        ("Nguyễn Thị Mai", "0988000012", "mai@gym.vn", "Yoga", "Sáng 7h-12h"),
        ("Hoàng Thanh Tùng", "0988000013", "tung@gym.vn", "HIIT", "Chiều 13h-18h"),
        ("Đặng Bảo Linh", "0988000014", "linhd@gym.vn", "Cardio, Giảm cân", "Tối 17h-21h"),
        ("Võ Minh Đức", "0988000015", "ducv@gym.vn", "Thể hình, Tăng cơ", "Sáng 6h-12h"),
        ("Lý Khánh Vy", "0988000016", "vyk@gym.vn", "Pilates, Yoga", "Chiều 13h-17h"),
        ("Ngô Anh Tuấn", "0988000017", "tuanhlv@gym.vn", "Chạy bộ, Cardio", "Sáng 5h-10h"),
        ("Đỗ Thanh Hà", "0988000018", "hado@gym.vn", "Dẻo dai, Bài cơ bản", "Tối 18h-21h"),
        ("Bùi Gia Hưng", "0988000019", "hungb@gym.vn", "CrossFit, HIIT, Tăng cơ", "Cả ngày 6h-21h"),
        ("Trương Mỹ Lan", "0988000020", "lant@gym.vn", "Fitness, Yoga, Giảm cân", "Chiều 14h-20h"),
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
        ("Ngồi dậy 3/4", "Bụng", "3 hiệp × 12 lần, nghỉ 60 giây giữa các hiệp."),
        ("Nghiêng người 45°", "Bụng", "3 hiệp × 15 lần, nghỉ 45 giây giữa các hiệp."),
        ("Xe đạp trên không", "Bụng", "3 hiệp × 20 lần, nghỉ 45 giây giữa các hiệp."),
        ("Plank", "Bụng", "Giữ tư thế 3 hiệp × 30 giây."),
        ("Plank nghiêng", "Bụng", "Giữ mỗi bên 3 hiệp × 20 giây."),
        ("Criss-cross", "Bụng", "3 hiệp × 16 lần, đổi chân đều nhau."),
        ("Russian twist", "Bụng", "3 hiệp × 20 lần, kiểm soát động tác."),
        ("Leg raise", "Bụng", "3 hiệp × 12 lần, tránh cong lưng."),
        ("Mountain climber", "Bụng", "3 hiệp × 30 giây, duy trì nhịp đều."),
        ("V-up", "Bụng", "3 hiệp × 12 lần, nghỉ 45 giây."),
        ("Bicycle crunch", "Bụng", "3 hiệp × 20 lần."),
        ("Dead bug", "Bụng", "3 hiệp × 10 lần mỗi bên."),
        ("Hollow hold", "Bụng", "Giữ tư thế 3 hiệp × 20 giây."),
        ("Side plank", "Bụng", "Giữ mỗi bên 3 hiệp × 30 giây."),
        ("Scissor kicks", "Bụng", "3 hiệp × 30 giây."),

        ("Kéo xà đơn", "Lưng", "3 hiệp × 10 lần, siết lưng giữa các lần."),
        ("Deadlift", "Lưng", "4 hiệp × 6 lần, giữ xương sống trung tính."),
        ("Lat pulldown", "Lưng", "3 hiệp × 12 lần."),
        ("Seated row", "Lưng", "3 hiệp × 12 lần."),
        ("One-arm dumbbell row", "Lưng", "3 hiệp × 12 lần mỗi bên."),
        ("T-bar row", "Lưng", "3 hiệp × 10 lần."),
        ("Pull-up", "Lưng", "3 hiệp × 8 lần."),
        ("Chin-up lưng", "Lưng", "3 hiệp × 8 lần."),
        ("Face pull", "Lưng", "3 hiệp × 15 lần."),
        ("Barbell row", "Lưng", "3 hiệp × 10 lần."),
        ("Dumbbell pullover lưng", "Lưng", "3 hiệp × 12 lần."),
        ("Back extension", "Lưng", "3 hiệp × 15 lần."),
        ("Good morning", "Lưng", "3 hiệp × 12 lần."),
        ("Cable straight-arm pulldown", "Lưng", "3 hiệp × 12 lần."),
        ("Renegade row", "Lưng", "3 hiệp × 8 lần mỗi bên."),

        ("Chạy bộ", "Tim mạch", "Chạy 20 phút ở cường độ vừa."),
        ("Đạp xe tại chỗ", "Tim mạch", "Đạp 20 phút với nhịp ổn định."),
        ("Jump rope", "Tim mạch", "5 hiệp × 1 phút."),
        ("High knees", "Tim mạch", "4 hiệp × 40 giây."),
        ("Burpee", "Tim mạch", "4 hiệp × 10 lần."),
        ("Mountain climber nhanh", "Tim mạch", "4 hiệp × 30 giây."),
        ("Jumping jack", "Tim mạch", "4 hiệp × 45 giây."),
        ("Leo thang", "Tim mạch", "4 hiệp × 30 giây."),
        ("Butt kicks", "Tim mạch", "4 hiệp × 40 giây."),
        ("Cầu thang", "Tim mạch", "Leo 15 phút."),
        ("Rowing machine", "Tim mạch", "Tập 15 phút ở cường độ vừa."),
        ("Elliptical", "Tim mạch", "Tập 20 phút."),
        ("Sprint 100m", "Tim mạch", "6 lần, nghỉ 60 giây."),
        ("Boxer shuffle", "Tim mạch", "5 hiệp × 45 giây."),
        ("Side-to-side hops", "Tim mạch", "4 hiệp × 30 giây."),

        ("Đẩy ngực với tạ đòn", "Ngực", "4 hiệp × 8 lần."),
        ("Hít đất", "Ngực", "3 hiệp × 12 lần."),
        ("Incline bench press", "Ngực", "3 hiệp × 10 lần."),
        ("Decline bench press", "Ngực", "3 hiệp × 10 lần."),
        ("Dumbbell fly", "Ngực", "3 hiệp × 12 lần."),
        ("Cable crossover", "Ngực", "3 hiệp × 15 lần."),
        ("Push-up rộng", "Ngực", "3 hiệp × 12 lần."),
        ("Diamond push-up", "Ngực", "3 hiệp × 10 lần."),
        ("Squeeze press", "Ngực", "3 hiệp × 12 lần."),
        ("Dumbbell pullover ngực", "Ngực", "3 hiệp × 12 lần."),
        ("Chest dip", "Ngực", "3 hiệp × 8 lần."),
        ("Pec deck", "Ngực", "3 hiệp × 15 lần."),
        ("Landmine press ngực", "Ngực", "3 hiệp × 10 lần mỗi bên."),
        ("Guillotine press", "Ngực", "3 hiệp × 10 lần."),
        ("Plate squeeze", "Ngực", "3 hiệp × 15 lần."),

        ("Wrist curl", "Cẳng tay", "3 hiệp × 15 lần."),
        ("Reverse wrist curl", "Cẳng tay", "3 hiệp × 15 lần."),
        ("Hammer curl cẳng tay", "Cẳng tay", "3 hiệp × 12 lần."),
        ("Farmer walk", "Cẳng tay", "4 hiệp × 30 giây."),
        ("Towel pull", "Cẳng tay", "3 hiệp × 30 giây."),
        ("Plate pinch", "Cẳng tay", "3 hiệp × 20 giây."),
        ("Wrist roller", "Cẳng tay", "3 hiệp × 10 vòng."),
        ("Barbell static hold", "Cẳng tay", "3 hiệp × 30 giây."),
        ("Reverse curl cẳng tay", "Cẳng tay", "3 hiệp × 12 lần."),
        ("Zottman curl", "Cẳng tay", "3 hiệp × 10 lần."),
        ("Behind-the-back wrist curl", "Cẳng tay", "3 hiệp × 15 lần."),
        ("Finger curl", "Cẳng tay", "3 hiệp × 15 lần."),
        ("Fat grip curl", "Cẳng tay", "3 hiệp × 10 lần."),
        ("Cable wrist curl", "Cẳng tay", "3 hiệp × 15 lần."),
        ("Gripper squeeze", "Cẳng tay", "3 hiệp × 20 lần."),

        ("Squat", "Cẳng chân", "4 hiệp × 8 lần."),
        ("Leg press", "Cẳng chân", "3 hiệp × 12 lần."),
        ("Lunge", "Cẳng chân", "3 hiệp × 12 lần mỗi bên."),
        ("Leg extension", "Cẳng chân", "3 hiệp × 15 lần."),
        ("Lying leg curl", "Cẳng chân", "3 hiệp × 12 lần."),
        ("Romanian deadlift", "Cẳng chân", "3 hiệp × 10 lần."),
        ("Bulgarian split squat", "Cẳng chân", "3 hiệp × 10 lần mỗi bên."),
        ("Goblet squat", "Cẳng chân", "3 hiệp × 12 lần."),
        ("Hack squat", "Cẳng chân", "3 hiệp × 10 lần."),
        ("Step-up", "Cẳng chân", "3 hiệp × 12 lần mỗi bên."),
        ("Standing calf raise", "Cẳng chân", "4 hiệp × 15 lần."),
        ("Seated calf raise", "Cẳng chân", "4 hiệp × 15 lần."),
        ("Hip thrust", "Cẳng chân", "3 hiệp × 12 lần."),
        ("Glute bridge", "Cẳng chân", "3 hiệp × 15 lần."),
        ("Wall sit", "Cẳng chân", "3 hiệp × 30 giây."),

        ("Neck flexion", "Cổ", "3 hiệp × 12 lần, với động tác từ từ."),
        ("Neck extension", "Cổ", "3 hiệp × 12 lần."),
        ("Neck lateral flexion", "Cổ", "3 hiệp × 12 lần mỗi bên."),
        ("Neck rotation", "Cổ", "3 hiệp × 10 lần mỗi bên."),
        ("Cervical isometric hold", "Cổ", "3 hiệp × 20 giây."),
        ("Chin tuck", "Cổ", "3 hiệp × 15 lần."),
        ("Head lift", "Cổ", "3 hiệp × 10 lần."),
        ("Resistance band neck extension", "Cổ", "3 hiệp × 12 lần."),
        ("Resistance band neck flexion", "Cổ", "3 hiệp × 12 lần."),
        ("Shrug nhẹ", "Cổ", "3 hiệp × 15 lần."),
        ("Side-lying neck raise", "Cổ", "3 hiệp × 12 lần mỗi bên."),
        ("Prone neck raise", "Cổ", "3 hiệp × 12 lần."),
        ("Cervical nod", "Cổ", "3 hiệp × 15 lần."),
        ("Neck stretch", "Cổ", "Giữ 20 giây mỗi bên."),
        ("Upper trapezius stretch", "Cổ", "Giữ 30 giây mỗi bên."),

        ("Đẩy vai với tạ đơn", "Vai", "3 hiệp × 10 lần."),
        ("Overhead press", "Vai", "4 hiệp × 8 lần."),
        ("Lateral raise", "Vai", "3 hiệp × 15 lần."),
        ("Front raise", "Vai", "3 hiệp × 12 lần."),
        ("Rear delt fly", "Vai", "3 hiệp × 15 lần."),
        ("Arnold press", "Vai", "3 hiệp × 10 lần."),
        ("Military press", "Vai", "4 hiệp × 8 lần."),
        ("Cable lateral raise", "Vai", "3 hiệp × 15 lần."),
        ("Face pull vai", "Vai", "3 hiệp × 15 lần."),
        ("Upright row", "Vai", "3 hiệp × 12 lần."),
        ("Dumbbell shrug", "Vai", "3 hiệp × 15 lần."),
        ("Landmine press vai", "Vai", "3 hiệp × 10 lần mỗi bên."),
        ("Push press", "Vai", "3 hiệp × 8 lần."),
        ("Plate front raise", "Vai", "3 hiệp × 12 lần."),
        ("Y-raise", "Vai", "3 hiệp × 12 lần."),

        ("Cuốn tạ đơn bắp tay", "Bắp tay", "3 hiệp × 12 lần."),
        ("Barbell curl", "Bắp tay", "3 hiệp × 10 lần."),
        ("Hammer curl bắp tay", "Bắp tay", "3 hiệp × 12 lần."),
        ("Incline dumbbell curl", "Bắp tay", "3 hiệp × 12 lần."),
        ("Preacher curl", "Bắp tay", "3 hiệp × 10 lần."),
        ("Concentration curl", "Bắp tay", "3 hiệp × 12 lần mỗi bên."),
        ("Cable curl", "Bắp tay", "3 hiệp × 15 lần."),
        ("Spider curl", "Bắp tay", "3 hiệp × 10 lần."),
        ("Reverse curl bắp tay", "Bắp tay", "3 hiệp × 12 lần."),
        ("EZ-bar curl", "Bắp tay", "3 hiệp × 10 lần."),
        ("Cross-body hammer curl", "Bắp tay", "3 hiệp × 12 lần mỗi bên."),
        ("Wide-grip curl", "Bắp tay", "3 hiệp × 12 lần."),
        ("Chin-up bắp tay", "Bắp tay", "3 hiệp × 8 lần."),
        ("Strict curl", "Bắp tay", "3 hiệp × 8 lần."),
        ("Machine curl", "Bắp tay", "3 hiệp × 15 lần."),
    ]
    exercise_video_ids = [
        "zAO0L9gX0RU", "o-SdYXk8kbs", "gkcne43FWVw", "Dhb48IRE1R0",
        "qTu49w5mBgk", "kTbQ8C9EXWk", "sPek-f6qlxI", "nQUof54Dl14",
        "yzAO8ozWfCQ", "SE_edaFo4Y8", "0I10wx3fg3c", "BLs0RVNTJXo",
    ]
    seeded_exercises = [
        (name, muscle_group, instructions,
         f"https://www.youtube.com/watch?v={exercise_video_ids[index % len(exercise_video_ids)]}")
        for index, (name, muscle_group, instructions) in enumerate(exercise_rows)
    ]
    db.executemany(
        "INSERT INTO exercises (name,muscle_group,instructions,video_url) VALUES (?,?,?,?)",
        seeded_exercises,
    )
