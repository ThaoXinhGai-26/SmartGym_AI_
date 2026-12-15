import json
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from flask import Flask, abort, jsonify, request, session, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash

from database import connect, get_or_create_secret_key, initialize
from providers import EmbeddingProviderError, get_embedding_provider
from assistant.chat import answer_question
from assistant.generator import GenerationError
from assistant.knowledge import KnowledgeIndexNotReady, index_status


ROOT = Path(__file__).resolve().parents[2]
CLIENT_DIR = ROOT / "Client"
app = Flask(__name__, static_folder=str(CLIENT_DIR), static_url_path="/static")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
initialize()
app.secret_key = os.environ.get("GYMMASTER_SECRET_KEY") or get_or_create_secret_key()
CARD_LOCK_REASONS = (
    "Vi phạm nội quy phòng tập",
    "Chưa thanh toán",
    "Gây mất trật tự",
    "Nguy cơ mất an toàn",
    "Khác",
)
MINIMUM_MEMBER_AGE = 13
ALLOWED_GENDERS = ("Nam", "Nữ", "Khác")


def db():
    if "database" not in request.environ:
        request.environ["database"] = connect()
    return request.environ["database"]


@app.teardown_request
def close_db(_error):
    connection = request.environ.pop("database", None)
    if connection is not None:
        connection.close()


def row_dict(row):
    return dict(row) if row is not None else None


def records(sql, values=()):
    return [dict(row) for row in db().execute(sql, values).fetchall()]


def record(sql, values=()):
    return row_dict(db().execute(sql, values).fetchone())


def body():
    if not request.is_json:
        abort(415, description="Request phải có Content-Type: application/json.")
    value = request.get_json()
    if not isinstance(value, dict):
        abort(400, description="Dữ liệu JSON không hợp lệ.")
    return value


def required(data, *fields):
    missing = [field for field in fields if data.get(field) is None or str(data[field]).strip() == ""]
    if missing:
        abort(400, description="Thiếu thông tin bắt buộc: " + ", ".join(missing))


def youtube_video_url(value):
    if value is None:
        value = ""
    if not isinstance(value, str):
        abort(400, description="Liên kết video phải là URL YouTube hợp lệ.")
    value = value.strip()
    if not value:
        return ""
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        abort(400, description="Liên kết video phải là URL YouTube hợp lệ.")
    host = parsed.hostname.lower()
    video_id = ""
    if host in ("youtu.be", "www.youtu.be"):
        video_id = parsed.path.strip("/").split("/")[0]
    elif host in ("youtube.com", "www.youtube.com", "m.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"):
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        else:
            path_parts = parsed.path.strip("/").split("/")
            if len(path_parts) == 2 and path_parts[0] in ("embed", "shorts", "live"):
                video_id = path_parts[1]
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        abort(400, description="Liên kết video phải là URL YouTube hợp lệ.")
    return f"https://www.youtube.com/watch?v={video_id}"


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return record(
        "SELECT id,name,email,phone,role,gender,birthdate,address,position,active FROM users WHERE id=?",
        (user_id,),
    )


def purge_expired_locked_cards():
    cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat(timespec="seconds")
    connection = connect()
    try:
        cursor = connection.execute(
            """DELETE FROM cards
               WHERE locked=1 AND locked_at IS NOT NULL
                 AND julianday(locked_at) <= julianday(?)""",
            (cutoff,),
        )
        connection.commit()
        return cursor.rowcount
    finally:
        connection.close()


def expired_card_cleanup_worker():
    while True:
        time.sleep(60)
        try:
            purge_expired_locked_cards()
        except sqlite3.Error:
            app.logger.exception("Không thể tự động xóa thẻ đã khóa quá 7 ngày.")


@app.before_request
def enforce_locked_member_access():
    if not request.path.startswith("/api/"):
        return
    purge_expired_locked_cards()
    if request.endpoint in ("get_session", "login", "logout"):
        return
    user = current_user()
    if user and user["role"] == "member":
        locked_card = record(
            """SELECT lock_reason FROM cards
               WHERE member_id=? AND locked=1 AND lock_reason!='Chờ thanh toán' LIMIT 1""",
            (user["id"],),
        )
        if locked_card:
            abort(403, description="Thẻ đang bị khóa: " + (locked_card["lock_reason"] or "chưa có lý do."))


def login_required(*roles):
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            user = current_user()
            if not user:
                abort(401, description="Vui lòng đăng nhập.")
            if not user["active"]:
                session.clear()
                abort(403, description="Tài khoản đã bị vô hiệu hóa.")
            if roles and user["role"] not in roles:
                abort(403, description="Bạn không có quyền thực hiện thao tác này.")
            request.environ["gym_user"] = user
            return function(*args, **kwargs)
        return wrapped
    return decorate


def get_package(package_id):
    package = record("SELECT * FROM packages WHERE id=?", (package_id,))
    if not package:
        abort(404, description="Không tìm thấy gói tập.")
    package["amenities"] = json.loads(package["amenities"])
    return package


def get_card(card_id):
    card = record(
        """SELECT c.*,u.name AS member_name,p.name AS package_name,p.price AS package_price,
                  p.duration_months,w.name AS workout_name
           FROM cards c JOIN users u ON u.id=c.member_id
           JOIN packages p ON p.id=c.package_id
           LEFT JOIN workout_plans w ON w.id=c.workout_plan_id WHERE c.id=?""",
        (card_id,),
    )
    if not card:
        abort(404, description="Không tìm thấy thẻ tập.")
    return card


def has_booking_package(member_id, package_id, require_staff_confirmation):
    sql = """SELECT c.id FROM cards c
             WHERE c.member_id=? AND c.package_id=? AND c.locked=0 AND c.expires_at>=?"""
    values = [member_id, package_id, date.today().isoformat()]
    if require_staff_confirmation:
        sql += """ AND (c.staff_id IS NOT NULL OR EXISTS (
                       SELECT 1 FROM payments p
                       WHERE p.card_id=c.id AND p.payment_type='Đăng ký'
                         AND p.status='Đã thanh toán' AND p.staff_id IS NOT NULL
                   ))"""
    return record(sql + " LIMIT 1", values) is not None


def reject_duplicate_active_package(member_id, package_id):
    duplicate = record(
        """SELECT id FROM cards
           WHERE member_id=? AND package_id=? AND expires_at>=?
           LIMIT 1""",
        (member_id, package_id, date.today().isoformat()),
    )
    if duplicate:
        abort(409, description="Hội viên đã có gói này còn hạn. Vui lòng gia hạn thẻ hiện tại.")


def next_card_id():
    return db().execute(
        """SELECT CASE WHEN NOT EXISTS (SELECT 1 FROM cards WHERE id=1) THEN 1
                  ELSE (
                      SELECT MIN(card.id + 1) FROM cards card
                      WHERE card.id > 0
                        AND NOT EXISTS (
                            SELECT 1 FROM cards following WHERE following.id=card.id + 1
                        )
                  )
               END"""
    ).fetchone()[0]


def valid_contact(data):
    if data.get("email") and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", data["email"]):
        abort(400, description="Email không hợp lệ.")
    if data.get("phone") and not re.fullmatch(r"0\d{9,10}", data["phone"]):
        abort(400, description="Số điện thoại phải có 10 hoặc 11 chữ số và bắt đầu bằng 0.")


def date_value(value, field):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        abort(400, description=f"Ngày {field} không hợp lệ (YYYY-MM-DD).")


def parse_clock(value):
    if not isinstance(value, str):
        return None
    match = re.fullmatch(r"(\d{1,2})(?::(\d{2})|h(?:\s*(\d{2}))?)?", value.strip(), re.IGNORECASE)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2) or match.group(3) or 0)
    if hour > 23 or minute > 59:
        return None
    return hour * 60 + minute


def trainer_schedule_ranges(schedule):
    if not isinstance(schedule, str):
        return []
    normalized = schedule.lower().replace("–", "-").replace("—", "-")
    if "cả ngày" in normalized or "toàn ngày" in normalized:
        return [(6 * 60, 21 * 60)]

    ranges = []
    pattern = re.compile(
        r"(\d{1,2}(?:[:.]\d{2}|h(?:\s*\d{2})?)?)\s*-\s*"
        r"(\d{1,2}(?:[:.]\d{2}|h(?:\s*\d{2})?)?)",
        re.IGNORECASE,
    )
    for start_text, end_text in pattern.findall(normalized):
        start_text = start_text.replace(".", ":")
        end_text = end_text.replace(".", ":")
        start = parse_clock(start_text)
        end = parse_clock(end_text)
        if start is not None and end is not None and end > start:
            ranges.append((start, end))
    if ranges:
        return ranges

    if "sáng" in normalized:
        return [(6 * 60, 12 * 60)]
    if "chiều" in normalized:
        return [(13 * 60, 21 * 60)]
    if "tối" in normalized:
        return [(17 * 60, 21 * 60)]
    return []


def validate_trainer_schedule(trainer_id, booking_time):
    trainer = record("SELECT name,schedule FROM trainers WHERE id=?", (trainer_id,))
    if not trainer:
        abort(404, description="Không tìm thấy huấn luyện viên.")

    if not re.fullmatch(r"\d{2}:\d{2}", str(booking_time)):
        abort(400, description="Giờ tập không hợp lệ (HH:MM).")
    try:
        hour, minute = (int(part) for part in str(booking_time).split(":"))
    except ValueError:
        abort(400, description="Giờ tập không hợp lệ (HH:MM).")
    if hour > 23 or minute > 59:
        abort(400, description="Giờ tập không hợp lệ (HH:MM).")

    minutes = hour * 60 + minute
    ranges = trainer_schedule_ranges(trainer["schedule"])
    if not ranges:
        abort(400, description=f"Lịch làm việc của {trainer['name']} chưa xác định được giờ làm.")
    if not any(start <= minutes <= end for start, end in ranges):
        allowed = ", ".join(
            f"{start // 60:02d}:{start % 60:02d}-{end // 60:02d}:{end % 60:02d}"
            for start, end in ranges
        )
        abort(
            400,
            description=f"Giờ tập nằm ngoài giờ làm việc của {trainer['name']} ({allowed}).",
        )


def valid_birthdate(data):
    birthdate = data.get("birthdate")
    if birthdate:
        parsed = date_value(birthdate, "sinh")
        today = date.today()
        if parsed > today:
            abort(400, description="Ngày sinh không được là ngày trong tương lai.")
        age = today.year - parsed.year - ((today.month, today.day) < (parsed.month, parsed.day))
        if age < MINIMUM_MEMBER_AGE:
            abort(400, description=f"Hội viên phải từ {MINIMUM_MEMBER_AGE} tuổi trở lên mới được đăng ký tập.")


def valid_gender(data):
    gender = data.get("gender", "")
    if gender is None:
        gender = ""
    if not isinstance(gender, str):
        abort(400, description="Giới tính không hợp lệ. Vui lòng chọn Nam, Nữ hoặc Khác.")
    gender = gender.strip()
    if gender and gender not in ALLOWED_GENDERS:
        abort(400, description="Giới tính không hợp lệ. Vui lòng chọn Nam, Nữ hoặc Khác.")
    data["gender"] = gender


@app.route("/")
def index():
    return send_from_directory(CLIENT_DIR, "index.html")


@app.get("/api/health")
def health():
    return jsonify(status="ok")


@app.post("/api/assistant/model-check")
@login_required("manager")
def assistant_model_check():
    try:
        return jsonify(get_embedding_provider().check())
    except EmbeddingProviderError as error:
        app.logger.exception("Không thể kết nối EmbeddingGemma 2.")
        return jsonify(status="unavailable", error=str(error)), 503


@app.post("/api/assistant/embeddings")
@login_required()
def assistant_embeddings():
    data = body()
    required(data, "text")
    text = data["text"]
    if not isinstance(text, str):
        abort(400, description="Trường text phải là chuỗi.")
    if len(text) > 12000:
        abort(413, description="Văn bản vượt quá giới hạn 12000 ký tự.")
    mode = data.get("mode", "query")
    if mode not in ("query", "document"):
        abort(400, description="mode phải là query hoặc document.")

    try:
        provider = get_embedding_provider()
        if mode == "query":
            vector = provider.embed_query(text)
        else:
            title = data.get("title")
            if title is not None and not isinstance(title, str):
                abort(400, description="Trường title phải là chuỗi.")
            vector = provider.embed_document(text, title=title)
    except EmbeddingProviderError as error:
        app.logger.exception("Không thể tạo embedding bằng EmbeddingGemma 2.")
        return jsonify(status="unavailable", error=str(error)), 503

    return jsonify(
        provider="embeddinggemma2",
        mode=mode,
        dimension=len(vector),
        embedding=vector,
    )


@app.get("/api/assistant/status")
@login_required("manager")
def assistant_status():
    return jsonify(
        index=index_status(),
        embedding_model_path=os.environ.get(
            "GYMMASTER_EMBEDDING_MODEL_PATH", r"D:\Models\embeddinggemma-2"
        ),
        chat_model_path=os.environ.get(
            "GYMMASTER_CHAT_MODEL_PATH", r"D:\Models\Qwen2.5-1.5B-Instruct"
        ),
    )


@app.post("/api/assistant/chat")
@login_required("member", "staff", "manager")
def assistant_chat():
    data = body()
    required(data, "message")
    message = data["message"]
    if not isinstance(message, str):
        abort(400, description="Trường message phải là chuỗi.")
    message = message.strip()
    if not message:
        abort(400, description="Hãy nhập câu hỏi.")
    if len(message) > 2000:
        abort(413, description="Câu hỏi vượt quá giới hạn 2000 ký tự.")
    user = request.environ["gym_user"]
    started = time.perf_counter()
    app.logger.info("Bắt đầu xử lý câu hỏi AI (vai trò=%s).", user["role"])
    try:
        result = answer_question(message, user["role"])
        app.logger.info("Hoàn tất câu hỏi AI sau %.1f giây.", time.perf_counter() - started)
        return jsonify(result)
    except KnowledgeIndexNotReady as error:
        return jsonify(error=str(error), setup_required=True), 503
    except (EmbeddingProviderError, GenerationError, RuntimeError, ValueError) as error:
        app.logger.exception("Trợ lý GymMaster không thể trả lời.")
        return jsonify(error=str(error)), 503


@app.get("/api/public-stats")
def public_stats():
    return jsonify(stats={
        "members": record("SELECT COUNT(*) AS n FROM users WHERE role='member'")["n"],
        "trainers": record("SELECT COUNT(*) AS n FROM trainers")["n"],
        "packages": record("SELECT COUNT(*) AS n FROM packages")["n"],
    })


@app.get("/api/session")
def get_session():
    user = current_user()
    if user and user["role"] == "member":
        user["locked_cards"] = records(
            """SELECT c.id,c.lock_reason,c.locked_at,p.name AS package_name
               FROM cards c JOIN packages p ON p.id=c.package_id
               WHERE c.member_id=? AND c.locked=1 AND c.lock_reason!='Chờ thanh toán'
               ORDER BY c.id""",
            (user["id"],),
        )
    return jsonify(user=user)


@app.post("/api/login")
def login():
    data = body()
    required(data, "email", "password")
    user = record("SELECT * FROM users WHERE email=? COLLATE NOCASE", (data["email"].strip(),))
    if not user or not user["active"] or not check_password_hash(user["password_hash"], data["password"]):
        abort(401, description="Email hoặc mật khẩu không chính xác.")
    session.clear()
    session["user_id"] = user["id"]
    return jsonify(user=current_user())


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(status="ok")


@app.post("/api/forgot-password")
def forgot_password():
    data = body()
    required(data, "email", "phone")
    if not isinstance(data["email"], str) or not isinstance(data["phone"], str):
        abort(400, description="Email và số điện thoại không hợp lệ.")
    email = data["email"].strip()
    phone = data["phone"].strip()
    user = record(
        """SELECT id FROM users
           WHERE email=? COLLATE NOCASE AND phone=? AND role='member' AND active=1""",
        (email, phone),
    )
    otp = f"{secrets.randbelow(1_000_000):06d}"
    now = datetime.now(timezone.utc)
    if user:
        db().execute(
            """UPDATE password_reset_otps SET consumed_at=?
               WHERE user_id=? AND consumed_at IS NULL""",
            (now.isoformat(timespec="seconds"), user["id"]),
        )
        db().execute(
            """INSERT INTO password_reset_otps (user_id,code_hash,created_at,expires_at)
               VALUES (?,?,?,?)""",
            (user["id"], password_reset_otp_hash(user["id"], otp),
             now.isoformat(timespec="seconds"),
             (now + timedelta(minutes=5)).isoformat(timespec="seconds")),
        )
        db().commit()
    return jsonify(
        message="Mã OTP mô phỏng đã được tạo. Mã có hiệu lực trong 5 phút.",
        demo_otp=otp,
    )


def password_reset_otp_hash(user_id, otp):
    message = f"{user_id}:{otp}".encode()
    secret = str(app.secret_key).encode()
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def registration_otp_hash(email, phone, otp):
    message = f"registration:{email.lower()}:{phone}:{otp}".encode()
    secret = str(app.secret_key).encode()
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def validate_registration_data(data):
    required(data, "name", "email", "phone", "password", "birthdate")
    if not all(isinstance(data[field], str) for field in ("name", "email", "phone", "password", "birthdate")):
        abort(400, description="Thông tin đăng ký không hợp lệ.")
    valid_contact(data)
    valid_birthdate(data)
    valid_gender(data)
    if len(data["password"]) < 6:
        abort(400, description="Mật khẩu cần có ít nhất 6 ký tự.")
    email = data["email"].strip()
    phone = data["phone"].strip()
    if record("SELECT id FROM users WHERE email=? COLLATE NOCASE", (email,)):
        abort(409, description="Email đã được sử dụng.")
    if record("SELECT id FROM users WHERE phone=?", (phone,)):
        abort(409, description="Số điện thoại đã được sử dụng.")
    return data


@app.post("/api/reset-password")
def reset_password():
    data = body()
    required(data, "email", "phone", "otp", "new_password")
    if not all(isinstance(data[key], str) for key in ("email", "phone", "otp", "new_password")):
        abort(400, description="Thông tin khôi phục mật khẩu không hợp lệ.")
    if not re.fullmatch(r"\d{6}", data["otp"]):
        abort(400, description="Mã OTP không hợp lệ hoặc đã hết hạn.")
    if len(data["new_password"]) < 6:
        abort(400, description="Mật khẩu mới cần có ít nhất 6 ký tự.")
    user = record(
        """SELECT id FROM users
           WHERE email=? COLLATE NOCASE AND phone=? AND role='member' AND active=1""",
        (data["email"].strip(), data["phone"].strip()),
    )
    if not user:
        abort(400, description="Mã OTP không hợp lệ hoặc đã hết hạn.")
    otp_record = record(
        """SELECT id,code_hash,expires_at,attempts FROM password_reset_otps
           WHERE user_id=? AND consumed_at IS NULL""",
        (user["id"],),
    )
    now = datetime.now(timezone.utc)
    if not otp_record or datetime.fromisoformat(otp_record["expires_at"]) <= now:
        abort(400, description="Mã OTP không hợp lệ hoặc đã hết hạn.")
    if otp_record["attempts"] >= 5:
        db().execute(
            "UPDATE password_reset_otps SET consumed_at=? WHERE id=?",
            (now.isoformat(timespec="seconds"), otp_record["id"]),
        )
        db().commit()
        abort(400, description="Bạn đã nhập sai OTP quá nhiều lần. Hãy yêu cầu mã mới.")
    if not hmac.compare_digest(
        otp_record["code_hash"], password_reset_otp_hash(user["id"], data["otp"])
    ):
        attempts = otp_record["attempts"] + 1
        db().execute(
            "UPDATE password_reset_otps SET attempts=?,consumed_at=? WHERE id=?",
            (attempts, now.isoformat(timespec="seconds") if attempts >= 5 else None,
             otp_record["id"]),
        )
        db().commit()
        abort(400, description=(
            "Bạn đã nhập sai OTP quá nhiều lần. Hãy yêu cầu mã mới."
            if attempts >= 5 else "Mã OTP không chính xác."
        ))
    db().execute(
        "UPDATE users SET password_hash=? WHERE id=?",
        (generate_password_hash(data["new_password"]), user["id"]),
    )
    db().execute(
        "UPDATE password_reset_otps SET consumed_at=? WHERE id=?",
        (now.isoformat(timespec="seconds"), otp_record["id"]),
    )
    db().commit()
    return jsonify(message="Đã đặt lại mật khẩu. Bạn có thể đăng nhập bằng mật khẩu mới.")


@app.post("/api/register/request-otp")
@app.post("/api/register/send-otp")
def request_registration_otp():
    data = body()
    validate_registration_data(data)
    email = data["email"].strip()
    phone = data["phone"].strip()
    otp = f"{secrets.randbelow(1_000_000):06d}"
    now = datetime.now(timezone.utc)
    db().execute(
        """UPDATE registration_otps SET consumed_at=?
           WHERE email=? COLLATE NOCASE AND phone=? AND consumed_at IS NULL""",
        (now.isoformat(timespec="seconds"), email, phone),
    )
    db().execute(
        """INSERT INTO registration_otps
           (email,phone,code_hash,payload,created_at,expires_at)
           VALUES (?,?,?,?,?,?)""",
        (email, phone, registration_otp_hash(email, phone, otp),
         json.dumps(data, ensure_ascii=False), now.isoformat(timespec="seconds"),
         (now + timedelta(minutes=5)).isoformat(timespec="seconds")),
    )
    db().commit()
    return jsonify(
        message="Mã OTP mô phỏng đã được tạo. Mã có hiệu lực trong 5 phút.",
        demo_otp=otp,
    )


@app.post("/api/register")
@app.post("/api/register/verify-otp")
def register():
    data = body()
    required(data, "email", "phone", "otp")
    if not all(isinstance(data[field], str) for field in ("email", "phone", "otp")):
        abort(400, description="Thông tin xác thực OTP không hợp lệ.")
    if not re.fullmatch(r"\d{6}", data["otp"]):
        abort(400, description="Mã OTP không hợp lệ hoặc đã hết hạn.")
    email = data["email"].strip()
    phone = data["phone"].strip()
    otp_record = record(
        """SELECT id,code_hash,payload,expires_at,attempts FROM registration_otps
           WHERE email=? COLLATE NOCASE AND phone=? AND consumed_at IS NULL""",
        (email, phone),
    )
    now = datetime.now(timezone.utc)
    if not otp_record or datetime.fromisoformat(otp_record["expires_at"]) <= now:
        abort(400, description="Mã OTP không hợp lệ hoặc đã hết hạn.")
    if otp_record["attempts"] >= 5:
        db().execute(
            "UPDATE registration_otps SET consumed_at=? WHERE id=?",
            (now.isoformat(timespec="seconds"), otp_record["id"]),
        )
        db().commit()
        abort(400, description="Bạn đã nhập sai OTP quá nhiều lần. Hãy yêu cầu mã mới.")
    if not hmac.compare_digest(
        otp_record["code_hash"], registration_otp_hash(email, phone, data["otp"])
    ):
        attempts = otp_record["attempts"] + 1
        db().execute(
            "UPDATE registration_otps SET attempts=?,consumed_at=? WHERE id=?",
            (attempts, now.isoformat(timespec="seconds") if attempts >= 5 else None,
             otp_record["id"]),
        )
        db().commit()
        abort(400, description=(
            "Bạn đã nhập sai OTP quá nhiều lần. Hãy yêu cầu mã mới."
            if attempts >= 5 else "Mã OTP không chính xác."
        ))
    pending = json.loads(otp_record["payload"])
    validate_registration_data(pending)
    cursor = db().execute(
        """INSERT INTO users (name,email,phone,password_hash,role,gender,birthdate,address)
           VALUES (?,?,?,?, 'member', ?, ?, ?)""",
        (pending["name"].strip(), pending["email"].strip(), pending["phone"].strip(),
         generate_password_hash(pending["password"]), pending.get("gender", "Nam"), pending["birthdate"],
         pending.get("address", "").strip()),
    )
    db().execute(
        "UPDATE registration_otps SET consumed_at=? WHERE id=?",
        (now.isoformat(timespec="seconds"), otp_record["id"]),
    )
    db().commit()
    session["user_id"] = cursor.lastrowid
    return jsonify(user=current_user()), 201


@app.post("/api/change-password")
@login_required()
def change_password():
    data = body()
    required(data, "current_password", "new_password")
    user = record("SELECT password_hash FROM users WHERE id=?", (request.environ["gym_user"]["id"],))
    if not check_password_hash(user["password_hash"], data["current_password"]):
        abort(400, description="Mật khẩu hiện tại không đúng.")
    if len(data["new_password"]) < 6:
        abort(400, description="Mật khẩu mới cần có ít nhất 6 ký tự.")
    db().execute("UPDATE users SET password_hash=? WHERE id=?",
                 (generate_password_hash(data["new_password"]), request.environ["gym_user"]["id"]))
    db().commit()
    return jsonify(status="ok")


@app.route("/api/profile", methods=["PUT"])
@login_required()
def profile():
    data = body()
    required(data, "name", "email", "phone", "birthdate")
    valid_contact(data)
    valid_birthdate(data)
    valid_gender(data)
    db().execute(
        """UPDATE users SET name=?,email=?,phone=?,gender=?,birthdate=?,address=? WHERE id=?""",
        (data["name"].strip(), data["email"].strip(), data["phone"].strip(),
         data.get("gender", ""), data.get("birthdate", ""), data.get("address", "").strip(),
         request.environ["gym_user"]["id"]),
    )
    db().commit()
    return jsonify(user=current_user())


@app.get("/api/packages")
def packages():
    values = records("SELECT * FROM packages ORDER BY id")
    for package in values:
        package["amenities"] = json.loads(package["amenities"])
    return jsonify(items=values)


@app.post("/api/packages")
@login_required("staff", "manager")
def create_package():
    data = body()
    required(data, "name", "price", "duration_months")
    price, duration = int(data["price"]), int(data["duration_months"])
    if price < 0 or duration <= 0:
        abort(400, description="Giá không âm và thời hạn phải lớn hơn 0.")
    cursor = db().execute(
        "INSERT INTO packages (name,price,duration_months,description,amenities) VALUES (?,?,?,?,?)",
        (data["name"].strip(), price, duration, data.get("description", "").strip(),
         json.dumps(data.get("amenities", []), ensure_ascii=False)),
    )
    db().commit()
    return jsonify(item=get_package(cursor.lastrowid)), 201


@app.put("/api/packages/<int:package_id>")
@login_required("staff", "manager")
def update_package(package_id):
    old = get_package(package_id)
    data = body()
    required(data, "name", "price", "duration_months")
    price, duration = int(data["price"]), int(data["duration_months"])
    if price < 0 or duration <= 0:
        abort(400, description="Giá không âm và thời hạn phải lớn hơn 0.")
    db().execute(
        """UPDATE packages SET name=?,price=?,duration_months=?,description=?,amenities=?
           WHERE id=?""",
        (data["name"].strip(), price, duration, data.get("description", "").strip(),
         json.dumps(data.get("amenities", old["amenities"]), ensure_ascii=False), package_id),
    )
    db().commit()
    return jsonify(item=get_package(package_id))


@app.delete("/api/packages/<int:package_id>")
@login_required("staff", "manager")
def delete_package(package_id):
    get_package(package_id)
    if record("SELECT id FROM cards WHERE package_id=? LIMIT 1", (package_id,)):
        abort(409, description="Gói đang được sử dụng bởi thẻ tập, không thể xóa.")
    db().execute("DELETE FROM packages WHERE id=?", (package_id,))
    db().commit()
    return jsonify(status="deleted")


@app.get("/api/members")
@login_required("staff", "manager")
def members():
    return jsonify(items=records(
        "SELECT id,name,email,phone,role,gender,birthdate,address,position,active FROM users WHERE role='member' ORDER BY id"
    ))


@app.post("/api/members")
@login_required("staff", "manager")
def create_member():
    data = body()
    required(data, "name", "email", "phone", "birthdate")
    valid_contact(data)
    valid_birthdate(data)
    valid_gender(data)
    cursor = db().execute(
        """INSERT INTO users (name,email,phone,password_hash,role,gender,birthdate,address)
           VALUES (?,?,?,?,'member',?,?,?)""",
        (data["name"].strip(), data["email"].strip(), data["phone"].strip(),
         generate_password_hash("123456"), data.get("gender", ""), data.get("birthdate", ""),
         data.get("address", "").strip()),
    )
    db().commit()
    return jsonify(item=record(
        "SELECT id,name,email,phone,role,gender,birthdate,address,position,active FROM users WHERE id=?",
        (cursor.lastrowid,),
    )), 201


@app.put("/api/members/<int:member_id>")
@login_required("staff", "manager")
def update_member(member_id):
    data = body()
    required(data, "name", "email", "phone", "birthdate")
    valid_contact(data)
    valid_birthdate(data)
    valid_gender(data)
    target = record("SELECT id FROM users WHERE id=? AND role='member'", (member_id,))
    if not target:
        abort(404, description="Không tìm thấy hội viên.")
    db().execute(
        "UPDATE users SET name=?,email=?,phone=?,gender=?,birthdate=?,address=? WHERE id=?",
        (data["name"].strip(), data["email"].strip(), data["phone"].strip(),
         data.get("gender", ""), data.get("birthdate", ""), data.get("address", "").strip(), member_id),
    )
    db().commit()
    return jsonify(item=record(
        "SELECT id,name,email,phone,role,gender,birthdate,address,position,active FROM users WHERE id=?",
        (member_id,),
    ))


@app.delete("/api/members/<int:member_id>")
@login_required("manager")
def delete_member(member_id):
    if not record("SELECT id FROM users WHERE id=? AND role='member'", (member_id,)):
        abort(404, description="Không tìm thấy hội viên.")
    db().execute("DELETE FROM users WHERE id=?", (member_id,))
    db().commit()
    return jsonify(status="deleted")


@app.get("/api/staff")
@login_required("manager")
def staff_list():
    return jsonify(items=records(
        """SELECT id,name,email,phone,role,gender,birthdate,address,position,active
           FROM users WHERE role IN ('staff','manager') ORDER BY id"""
    ))


@app.post("/api/staff")
@login_required("manager")
def create_staff():
    data = body()
    required(data, "name", "email", "phone", "role", "position")
    valid_contact(data)
    valid_gender(data)
    if data["role"] not in ("staff", "manager"):
        abort(400, description="Vai trò nhân sự không hợp lệ.")
    cursor = db().execute(
        """INSERT INTO users (name,email,phone,password_hash,role,gender,birthdate,address,position)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        (data["name"].strip(), data["email"].strip(), data["phone"].strip(),
         generate_password_hash("123456"), data["role"], data.get("gender", ""),
         data.get("birthdate", ""), data.get("address", "").strip(), data["position"].strip()),
    )
    db().commit()
    return jsonify(item=record(
        "SELECT id,name,email,phone,role,gender,birthdate,address,position,active FROM users WHERE id=?",
        (cursor.lastrowid,),
    )), 201


@app.route("/api/staff/<int:user_id>", methods=["PUT", "DELETE"])
@login_required("manager")
def manage_staff(user_id):
    if user_id == request.environ["gym_user"]["id"]:
        abort(400, description="Không thể xóa hoặc sửa trạng thái tài khoản của chính bạn.")
    target = record("SELECT * FROM users WHERE id=? AND role IN ('staff','manager')", (user_id,))
    if not target:
        abort(404, description="Không tìm thấy nhân sự.")
    if request.method == "DELETE":
        db().execute("DELETE FROM users WHERE id=?", (user_id,))
        db().commit()
        return jsonify(status="deleted")
    data = body()
    if "active" in data:
        db().execute("UPDATE users SET active=? WHERE id=?", (1 if data["active"] else 0, user_id))
    else:
        required(data, "name", "email", "phone", "role", "position")
        valid_contact(data)
        valid_gender(data)
        if data["role"] not in ("staff", "manager"):
            abort(400, description="Vai trò nhân sự không hợp lệ.")
        db().execute(
            """UPDATE users SET name=?,email=?,phone=?,role=?,gender=?,birthdate=?,address=?,position=?
               WHERE id=?""",
            (data["name"].strip(), data["email"].strip(), data["phone"].strip(), data["role"],
             data.get("gender", ""), data.get("birthdate", ""), data.get("address", "").strip(),
             data["position"].strip(), user_id),
        )
    db().commit()
    return jsonify(item=record(
        "SELECT id,name,email,phone,role,gender,birthdate,address,position,active FROM users WHERE id=?",
        (user_id,),
    ))


@app.get("/api/cards")
@login_required()
def cards():
    user = request.environ["gym_user"]
    sql = """SELECT c.*,u.name AS member_name,p.name AS package_name,p.price AS package_price,
                    p.duration_months,w.name AS workout_name
             FROM cards c JOIN users u ON u.id=c.member_id JOIN packages p ON p.id=c.package_id
             LEFT JOIN workout_plans w ON w.id=c.workout_plan_id"""
    values = ()
    if user["role"] == "member":
        sql += """ WHERE c.member_id=? AND NOT EXISTS (
                       SELECT 1 FROM payments pending
                       WHERE pending.card_id=c.id
                         AND pending.payment_type='Đăng ký'
                         AND pending.status IN ('Chờ thanh toán','Đã thanh toán')
                         AND pending.staff_id IS NULL
                   )"""
        values = (user["id"],)
    sql += " ORDER BY c.id DESC"
    return jsonify(items=records(sql, values))


@app.post("/api/cards")
@login_required("staff", "manager")
def create_card():
    data = body()
    required(data, "member_id", "package_id", "issued_at", "expires_at")
    start, end = date_value(data["issued_at"], "cấp"), date_value(data["expires_at"], "hết hạn")
    if end <= start:
        abort(400, description="Ngày hết hạn phải sau ngày cấp.")
    if not record("SELECT id FROM users WHERE id=? AND role='member'", (data["member_id"],)):
        abort(404, description="Không tìm thấy hội viên.")
    get_package(int(data["package_id"]))
    db().execute("BEGIN IMMEDIATE")
    reject_duplicate_active_package(data["member_id"], int(data["package_id"]))
    card_id = next_card_id()
    cursor = db().execute(
        """INSERT INTO cards (id,member_id,package_id,staff_id,workout_plan_id,issued_at,expires_at,locked)
           VALUES (?,?,?,?,?,?,?,0)""",
        (card_id, data["member_id"], data["package_id"], request.environ["gym_user"]["id"],
         data.get("workout_plan_id") or None, start.isoformat(), end.isoformat()),
    )
    db().commit()
    return jsonify(item=get_card(cursor.lastrowid)), 201


@app.put("/api/cards/<int:card_id>")
@login_required("staff", "manager")
def update_card(card_id):
    card = get_card(card_id)
    data = body()
    if "lock_reason" in data:
        reason = data["lock_reason"]
        note = data.get("lock_note", "")
        if reason not in CARD_LOCK_REASONS:
            abort(400, description="Lý do khóa thẻ không hợp lệ.")
        if not isinstance(note, str) or len(note.strip()) > 500:
            abort(400, description="Ghi chú khóa thẻ không hợp lệ.")
        if reason == "Khác" and not note.strip():
            abort(400, description="Vui lòng nhập ghi chú khi chọn lý do Khác.")
        lock_reason = reason + (": " + note.strip() if note.strip() else "")
        locked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        db().execute(
            "UPDATE cards SET locked=1,lock_reason=?,locked_at=? WHERE id=?",
            (lock_reason, locked_at, card_id),
        )
    elif "locked" in data:
        if data["locked"] is not False:
            abort(400, description="Khi khóa thẻ cần chọn lý do khóa.")
        db().execute(
            "UPDATE cards SET locked=0,lock_reason='',locked_at=NULL WHERE id=?",
            (card_id,),
        )
    elif data.get("action") == "extend":
        from calendar import monthrange
        current = max(date_value(card["expires_at"], "hết hạn"), date.today())
        months = int(card["duration_months"])
        month_index = current.month - 1 + months
        year, month = current.year + month_index // 12, month_index % 12 + 1
        day = min(current.day, monthrange(year, month)[1])
        if card["lock_reason"] == "Chờ thanh toán":
            db().execute(
                "UPDATE cards SET expires_at=?,locked=0,lock_reason='',locked_at=NULL WHERE id=?",
                (date(year, month, day).isoformat(), card_id),
            )
        else:
            db().execute("UPDATE cards SET expires_at=? WHERE id=?",
                         (date(year, month, day).isoformat(), card_id))
    else:
        required(data, "member_id", "package_id", "issued_at", "expires_at")
        start, end = date_value(data["issued_at"], "cấp"), date_value(data["expires_at"], "hết hạn")
        if end <= start:
            abort(400, description="Ngày hết hạn phải sau ngày cấp.")
        db().execute(
            """UPDATE cards SET member_id=?,package_id=?,workout_plan_id=?,issued_at=?,expires_at=?
               WHERE id=?""",
            (data["member_id"], data["package_id"], data.get("workout_plan_id") or None,
             start.isoformat(), end.isoformat(), card_id),
        )
    db().commit()
    return jsonify(item=get_card(card_id))


@app.delete("/api/cards/<int:card_id>")
@login_required("staff", "manager")
def delete_card(card_id):
    get_card(card_id)
    db().execute("DELETE FROM cards WHERE id=?", (card_id,))
    db().commit()
    return jsonify(status="deleted")


def add_payment(card_id, method, payment_type, status, staff_id):
    card = get_card(card_id)
    if payment_type not in ("Đăng ký", "Gia hạn"):
        abort(400, description="Loại giao dịch không hợp lệ.")
    if status == "Đã thanh toán" and payment_type == "Gia hạn":
        update_data = {"action": "extend"}
        # A local checkout extends from today or the current expiry, whichever is later.
        from calendar import monthrange
        current = max(date_value(card["expires_at"], "hết hạn"), date.today())
        month_index = current.month - 1 + int(card["duration_months"])
        year, month = current.year + month_index // 12, month_index % 12 + 1
        expiry = date(year, month, min(current.day, monthrange(year, month)[1])).isoformat()
        if card["lock_reason"] == "Chờ thanh toán":
            db().execute(
                "UPDATE cards SET expires_at=?,locked=0,lock_reason='',locked_at=NULL WHERE id=?",
                (expiry, card_id),
            )
        else:
            db().execute("UPDATE cards SET expires_at=? WHERE id=?", (expiry, card_id))
    invoice = "HD-" + datetime.now().strftime("%Y%m%d%H%M%S%f")
    cursor = db().execute(
        """INSERT INTO payments
           (card_id,staff_id,paid_at,amount,method,status,payment_type,invoice_number)
           VALUES (?,?,?,?,?,?,?,?)""",
        (card_id, staff_id, date.today().isoformat(), card["package_price"], method, status,
         payment_type, invoice),
    )
    if status == "Chờ thanh toán":
        if not card["locked"]:
            locked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
            db().execute(
                "UPDATE cards SET locked=1,lock_reason='Chờ thanh toán',locked_at=? WHERE id=?",
                (locked_at, card_id),
            )
    db().commit()
    return record(
        """SELECT p.*,u.name AS member_name,pkg.name AS package_name
           FROM payments p JOIN cards c ON c.id=p.card_id JOIN users u ON u.id=c.member_id
           JOIN packages pkg ON pkg.id=c.package_id WHERE p.id=?""",
        (cursor.lastrowid,),
    )


@app.get("/api/payments")
@login_required("staff", "manager")
def payments():
    return jsonify(items=records(
        """SELECT p.*,u.name AS member_name,pkg.name AS package_name,c.member_id
           FROM payments p JOIN cards c ON c.id=p.card_id JOIN users u ON u.id=c.member_id
           JOIN packages pkg ON pkg.id=c.package_id ORDER BY p.id DESC"""
    ))


@app.get("/api/my-payments")
@login_required()
def my_payments():
    user = request.environ["gym_user"]
    sql = """SELECT p.*,u.name AS member_name,pkg.name AS package_name,c.member_id,c.package_id
             FROM payments p JOIN cards c ON c.id=p.card_id JOIN users u ON u.id=c.member_id
             JOIN packages pkg ON pkg.id=c.package_id"""
    values = ()
    if user["role"] == "member":
        sql += " WHERE c.member_id=?"
        values = (user["id"],)
    return jsonify(items=records(sql + " ORDER BY p.id DESC", values))


@app.post("/api/payments")
@login_required("staff", "manager")
def create_payment():
    data = body()
    required(data, "card_id", "method", "payment_type")
    if data["method"] not in ("Tiền mặt", "Chuyển khoản", "Thẻ"):
        abort(400, description="Phương thức thanh toán không hợp lệ.")
    payment = add_payment(int(data["card_id"]), data["method"], data["payment_type"],
                          "Đã thanh toán", request.environ["gym_user"]["id"])
    return jsonify(item=payment), 201


@app.post("/api/checkout")
@login_required("member")
def checkout():
    data = body()
    required(data, "package_id", "method")
    package = get_package(int(data["package_id"]))
    method_map = {"qr": "Chuyển khoản QR (mô phỏng)", "card": "Thẻ (mô phỏng)",
                  "momo": "Ví MoMo (mô phỏng)", "cash": "Tiền mặt tại quầy"}
    if data["method"] not in method_map:
        abort(400, description="Phương thức thanh toán không hợp lệ.")
    user_id = request.environ["gym_user"]["id"]
    card_id = data.get("card_id")
    payment_type = "Gia hạn" if card_id else "Đăng ký"
    if card_id:
        card = get_card(int(card_id))
        if card["member_id"] != user_id:
            abort(403, description="Thẻ tập không thuộc tài khoản hiện tại.")
        if card["package_id"] != package["id"]:
            abort(400, description="Gói tập không khớp với thẻ.")
    else:
        today = date.today()
        from calendar import monthrange
        month_index = today.month - 1 + package["duration_months"]
        year, month = today.year + month_index // 12, month_index % 12 + 1
        expiry = date(year, month, min(today.day, monthrange(year, month)[1]))
        db().execute("BEGIN IMMEDIATE")
        reject_duplicate_active_package(user_id, package["id"])
        card_id = next_card_id()
        cursor = db().execute(
            """INSERT INTO cards (id,member_id,package_id,issued_at,expires_at,locked)
               VALUES (?,?,?,?,?,?)""",
            (card_id, user_id, package["id"], today.isoformat(), expiry.isoformat(),
             0),
        )
        card_id = cursor.lastrowid
    status = "Chờ thanh toán" if data["method"] == "cash" else "Đã thanh toán"
    item = add_payment(card_id, method_map[data["method"]], payment_type, status, None)
    return jsonify(item=item), 201


@app.put("/api/payments/<int:payment_id>")
@login_required("staff", "manager")
def confirm_payment(payment_id):
    payment = record("SELECT * FROM payments WHERE id=?", (payment_id,))
    if not payment:
        abort(404, description="Không tìm thấy giao dịch.")
    if payment["status"] not in ("Chờ thanh toán", "Đã thanh toán") or payment["staff_id"]:
        abort(409, description="Giao dịch đã được xác nhận hoặc không thể xác nhận.")
    if payment["payment_type"] == "Gia hạn" and payment["status"] == "Chờ thanh toán":
        card = get_card(payment["card_id"])
        from calendar import monthrange
        current = max(date_value(card["expires_at"], "hết hạn"), date.today())
        month_index = current.month - 1 + int(card["duration_months"])
        year, month = current.year + month_index // 12, month_index % 12 + 1
        expiry = date(year, month, min(current.day, monthrange(year, month)[1]))
        if card["lock_reason"] == "Chờ thanh toán":
            db().execute(
                "UPDATE cards SET expires_at=?,locked=0,lock_reason='',locked_at=NULL WHERE id=?",
                (expiry.isoformat(), payment["card_id"]),
            )
        else:
            db().execute("UPDATE cards SET expires_at=? WHERE id=?",
                         (expiry.isoformat(), payment["card_id"]))
    else:
        db().execute(
            """UPDATE cards SET locked=0,lock_reason='',locked_at=NULL
               WHERE id=? AND lock_reason='Chờ thanh toán'""",
            (payment["card_id"],),
        )
    db().execute("UPDATE payments SET status='Đã thanh toán',staff_id=? WHERE id=?",
                 (request.environ["gym_user"]["id"], payment_id))
    db().commit()
    return jsonify(item=record("SELECT * FROM payments WHERE id=?", (payment_id,)))


@app.delete("/api/payments/<int:payment_id>")
@login_required("staff", "manager")
def cancel_payment(payment_id):
    if not record("SELECT id FROM payments WHERE id=?", (payment_id,)):
        abort(404, description="Không tìm thấy giao dịch.")
    db().execute("UPDATE payments SET status='Đã hủy' WHERE id=?", (payment_id,))
    db().commit()
    return jsonify(status="cancelled")


@app.get("/api/trainers")
@login_required()
def trainers():
    return jsonify(items=records("SELECT * FROM trainers ORDER BY id"))


@app.route("/api/trainers", methods=["POST"])
@login_required("manager")
def create_trainer():
    data = body()
    required(data, "name", "phone", "email", "specialty", "schedule")
    valid_contact(data)
    cursor = db().execute(
        "INSERT INTO trainers (name,phone,email,specialty,schedule) VALUES (?,?,?,?,?)",
        tuple(data[key].strip() for key in ("name", "phone", "email", "specialty", "schedule")),
    )
    db().commit()
    return jsonify(item=record("SELECT * FROM trainers WHERE id=?", (cursor.lastrowid,))), 201


@app.route("/api/trainers/<int:trainer_id>", methods=["PUT", "DELETE"])
@login_required("manager")
def manage_trainer(trainer_id):
    if not record("SELECT id FROM trainers WHERE id=?", (trainer_id,)):
        abort(404, description="Không tìm thấy huấn luyện viên.")
    if request.method == "DELETE":
        if record("SELECT id FROM bookings WHERE trainer_id=? AND status!='Đã hủy' AND booking_date>=?",
                  (trainer_id, date.today().isoformat())):
            abort(409, description="Huấn luyện viên còn lịch tập sắp tới, không thể xóa.")
        db().execute("DELETE FROM trainers WHERE id=?", (trainer_id,))
        db().commit()
        return jsonify(status="deleted")
    data = body()
    required(data, "name", "phone", "email", "specialty", "schedule")
    valid_contact(data)
    db().execute(
        "UPDATE trainers SET name=?,phone=?,email=?,specialty=?,schedule=? WHERE id=?",
        tuple(data[key].strip() for key in ("name", "phone", "email", "specialty", "schedule"))
        + (trainer_id,),
    )
    db().commit()
    return jsonify(item=record("SELECT * FROM trainers WHERE id=?", (trainer_id,)))


@app.get("/api/bookings")
@login_required()
def bookings():
    user = request.environ["gym_user"]
    sql = """SELECT b.*,u.name AS member_name,t.name AS trainer_name,p.name AS package_name
             FROM bookings b JOIN users u ON u.id=b.member_id JOIN trainers t ON t.id=b.trainer_id
             LEFT JOIN packages p ON p.id=b.package_id"""
    values = ()
    if user["role"] == "member":
        sql += " WHERE b.member_id=?"
        values = (user["id"],)
    return jsonify(items=records(sql + " ORDER BY b.booking_date,b.booking_time", values))


@app.post("/api/bookings")
@login_required()
def create_booking():
    data = body()
    required(data, "trainer_id", "package_id", "booking_date", "booking_time")
    user = request.environ["gym_user"]
    member_id = int(data.get("member_id", user["id"]))
    try:
        package_id = int(data["package_id"])
    except (TypeError, ValueError):
        abort(400, description="Gói tập không hợp lệ.")
    if user["role"] == "member" and member_id != user["id"]:
        abort(403, description="Bạn chỉ có thể đặt lịch cho chính mình.")
    if not record("SELECT id FROM users WHERE id=? AND role='member'", (member_id,)):
        abort(404, description="Không tìm thấy hội viên.")
    if not record("SELECT id FROM trainers WHERE id=?", (data["trainer_id"],)):
        abort(404, description="Không tìm thấy huấn luyện viên.")
    try:
        trainer_id = int(data["trainer_id"])
    except (TypeError, ValueError):
        abort(400, description="Huấn luyện viên không hợp lệ.")
    validate_trainer_schedule(trainer_id, data["booking_time"])
    get_package(package_id)
    if date_value(data["booking_date"], "tập") < date.today():
        abort(400, description="Ngày tập không được ở quá khứ.")
    if not has_booking_package(member_id, package_id, user["role"] == "member"):
        if user["role"] == "member":
            abort(400, description="Gói tập phải có thẻ còn hạn và được nhân viên xác nhận trước khi đặt lịch.")
        abort(400, description="Hội viên chưa có thẻ còn hạn cho gói tập đã chọn.")
    if record(
        """SELECT id FROM bookings WHERE trainer_id=? AND booking_date=? AND booking_time=?
           AND status!='Đã hủy' LIMIT 1""",
        (data["trainer_id"], data["booking_date"], data["booking_time"]),
    ):
        abort(409, description="Huấn luyện viên đã có lịch ở khung giờ này.")
    status = "Chờ xác nhận" if user["role"] == "member" else "Đã xác nhận"
    cursor = db().execute(
        """INSERT INTO bookings (member_id,package_id,trainer_id,booking_date,booking_time,note,status)
           VALUES (?,?,?,?,?,?,?)""",
        (member_id, package_id, data["trainer_id"], data["booking_date"], data["booking_time"],
         data.get("note", "").strip(), status),
    )
    db().commit()
    return jsonify(item=record(
        """SELECT b.*,u.name AS member_name,t.name AS trainer_name,p.name AS package_name FROM bookings b
           JOIN users u ON u.id=b.member_id JOIN trainers t ON t.id=b.trainer_id
           LEFT JOIN packages p ON p.id=b.package_id WHERE b.id=?""",
        (cursor.lastrowid,),
    )), 201


@app.route("/api/bookings/<int:booking_id>", methods=["PUT", "DELETE"])
@login_required()
def manage_booking(booking_id):
    booking = record("SELECT * FROM bookings WHERE id=?", (booking_id,))
    if not booking:
        abort(404, description="Không tìm thấy lịch tập.")
    user = request.environ["gym_user"]
    if user["role"] == "member":
        if booking["member_id"] != user["id"]:
            abort(403, description="Bạn không có quyền với lịch tập này.")
        data = body()
        if data.get("status") != "Đã hủy" or booking["status"] != "Chờ xác nhận":
            abort(403, description="Hội viên chỉ có thể hủy lịch đang chờ xác nhận.")
        db().execute("UPDATE bookings SET status='Đã hủy' WHERE id=?", (booking_id,))
    elif request.method == "DELETE":
        db().execute("DELETE FROM bookings WHERE id=?", (booking_id,))
    else:
        data = body()
        if "status" in data:
            if data["status"] not in ("Chờ xác nhận", "Đã xác nhận", "Hoàn thành", "Đã hủy"):
                abort(400, description="Trạng thái lịch không hợp lệ.")
            db().execute("UPDATE bookings SET status=? WHERE id=?", (data["status"], booking_id))
        else:
            required(data, "member_id", "package_id", "trainer_id", "booking_date", "booking_time")
            try:
                member_id = int(data["member_id"])
                package_id = int(data["package_id"])
                trainer_id = int(data["trainer_id"])
            except (TypeError, ValueError):
                abort(400, description="Hội viên hoặc gói tập không hợp lệ.")
            if not record("SELECT id FROM users WHERE id=? AND role='member'", (member_id,)):
                abort(404, description="Không tìm thấy hội viên.")
            get_package(package_id)
            if not has_booking_package(member_id, package_id, False):
                abort(400, description="Hội viên chưa có thẻ còn hạn cho gói tập đã chọn.")
            if date_value(data["booking_date"], "tập") < date.today():
                abort(400, description="Ngày tập không được ở quá khứ.")
            validate_trainer_schedule(trainer_id, data["booking_time"])
            if record(
                """SELECT id FROM bookings WHERE trainer_id=? AND booking_date=? AND booking_time=?
                  AND status!='Đã hủy' AND id!=? LIMIT 1""",
                (trainer_id, data["booking_date"], data["booking_time"], booking_id),
            ):
                abort(409, description="Huấn luyện viên đã có lịch ở khung giờ này.")
            db().execute(
                """UPDATE bookings SET member_id=?,package_id=?,trainer_id=?,booking_date=?,booking_time=?,note=?
                   WHERE id=?""",
                (member_id, package_id, trainer_id, data["booking_date"], data["booking_time"],
                 data.get("note", "").strip(), booking_id),
            )
    db().commit()
    return jsonify(status="updated")


@app.get("/api/feedback")
@login_required()
def feedback_list():
    user = request.environ["gym_user"]
    sql = """SELECT f.*,u.name AS member_name,p.name AS package_name
             FROM feedback f JOIN users u ON u.id=f.member_id
             LEFT JOIN packages p ON p.id=f.package_id"""
    values = ()
    if user["role"] == "member":
        sql += " WHERE f.member_id=?"
        values = (user["id"],)
    return jsonify(items=records(sql + " ORDER BY f.id DESC", values))


@app.post("/api/feedback")
@login_required("member")
def create_feedback():
    data = body()
    required(data, "category", "content")
    package_id = data.get("package_id")
    if package_id not in ("", None):
        try:
            package_id = int(package_id)
        except (TypeError, ValueError):
            abort(400, description="Gói tập không hợp lệ.")
        if not record(
            "SELECT id FROM cards WHERE member_id=? AND package_id=? LIMIT 1",
            (request.environ["gym_user"]["id"], package_id),
        ):
            abort(400, description="Bạn chỉ có thể phản hồi về gói tập đã đăng ký.")
    else:
        package_id = None
    cursor = db().execute(
        """INSERT INTO feedback (member_id,package_id,created_at,category,content)
           VALUES (?,?,?,?,?)""",
        (request.environ["gym_user"]["id"], package_id, date.today().isoformat(),
         data["category"].strip(), data["content"].strip()),
    )
    db().commit()
    return jsonify(item=record("SELECT * FROM feedback WHERE id=?", (cursor.lastrowid,))), 201


@app.route("/api/feedback/<int:feedback_id>", methods=["PUT", "DELETE"])
@login_required("staff", "manager")
def manage_feedback(feedback_id):
    if not record("SELECT id FROM feedback WHERE id=?", (feedback_id,)):
        abort(404, description="Không tìm thấy phản hồi.")
    if request.method == "DELETE":
        db().execute("DELETE FROM feedback WHERE id=?", (feedback_id,))
    else:
        data = body()
        if "response" in data:
            required(data, "response")
            db().execute(
                "UPDATE feedback SET response=?,status='Đã xử lý' WHERE id=?",
                (data["response"].strip(), feedback_id),
            )
        else:
            required(data, "status")
            if data["status"] not in ("Chưa phản hồi", "Đã xử lý"):
                abort(400, description="Trạng thái phản hồi không hợp lệ.")
            db().execute("UPDATE feedback SET status=? WHERE id=?", (data["status"], feedback_id))
    db().commit()
    return jsonify(status="updated")


@app.get("/api/exercises")
@login_required()
def exercise_list():
    return jsonify(items=records("SELECT * FROM exercises ORDER BY id"))


@app.route("/api/exercises", methods=["POST"])
@login_required("staff", "manager")
def create_exercise():
    data = body()
    required(data, "name", "muscle_group")
    cursor = db().execute(
        "INSERT INTO exercises (name,muscle_group,instructions,video_url) VALUES (?,?,?,?)",
        (data["name"].strip(), data["muscle_group"].strip(), data.get("instructions", "").strip(),
         youtube_video_url(data.get("video_url"))),
    )
    db().commit()
    return jsonify(item=record("SELECT * FROM exercises WHERE id=?", (cursor.lastrowid,))), 201


@app.route("/api/exercises/<int:exercise_id>", methods=["PUT", "DELETE"])
@login_required("staff", "manager")
def manage_exercise(exercise_id):
    if not record("SELECT id FROM exercises WHERE id=?", (exercise_id,)):
        abort(404, description="Không tìm thấy bài tập.")
    if request.method == "DELETE":
        db().execute("DELETE FROM exercises WHERE id=?", (exercise_id,))
    else:
        data = body()
        required(data, "name", "muscle_group")
        db().execute(
            "UPDATE exercises SET name=?,muscle_group=?,instructions=?,video_url=? WHERE id=?",
            (data["name"].strip(), data["muscle_group"].strip(),
             data.get("instructions", "").strip(), youtube_video_url(data.get("video_url")), exercise_id),
        )
    db().commit()
    if request.method == "PUT":
        return jsonify(item=record("SELECT * FROM exercises WHERE id=?", (exercise_id,)))
    return jsonify(status="updated")


@app.get("/api/workout-plans")
@login_required()
def workout_plan_list():
    return jsonify(items=records("SELECT * FROM workout_plans ORDER BY id"))


@app.route("/api/workout-plans", methods=["POST"])
@login_required("staff", "manager")
def create_workout_plan():
    data = body()
    required(data, "name", "duration_months", "program")
    duration, sessions = int(data["duration_months"]), int(data.get("personal_training_sessions", 0))
    if duration <= 0 or sessions < 0:
        abort(400, description="Thời lượng phải lớn hơn 0 và số buổi PT không âm.")
    cursor = db().execute(
        """INSERT INTO workout_plans
           (name,personal_training_sessions,group_classes,duration_months,program) VALUES (?,?,?,?,?)""",
        (data["name"].strip(), sessions, data.get("group_classes", "Không"),
         duration, data["program"].strip()),
    )
    db().commit()
    return jsonify(item=record("SELECT * FROM workout_plans WHERE id=?", (cursor.lastrowid,))), 201


@app.delete("/api/workout-plans/<int:plan_id>")
@login_required("staff", "manager")
def delete_workout_plan(plan_id):
    if not record("SELECT id FROM workout_plans WHERE id=?", (plan_id,)):
        abort(404, description="Không tìm thấy kế hoạch tập.")
    db().execute("DELETE FROM workout_plans WHERE id=?", (plan_id,))
    db().commit()
    return jsonify(status="deleted")


@app.get("/api/overview")
@login_required("staff", "manager")
def overview():
    today = date.today().isoformat()
    stats = {
        "members": record("SELECT COUNT(*) AS n FROM users WHERE role='member'")["n"],
        "active_cards": record("SELECT COUNT(*) AS n FROM cards WHERE locked=0 AND expires_at>=?", (today,))["n"],
        "revenue": record("SELECT COALESCE(SUM(amount),0) AS n FROM payments WHERE status='Đã thanh toán'")["n"],
        "open_feedback": record("SELECT COUNT(*) AS n FROM feedback WHERE status!='Đã xử lý'")["n"],
    }
    stats["expiring_cards"] = records(
        """SELECT c.id,c.expires_at,u.name AS member_name,p.name AS package_name
           FROM cards c JOIN users u ON u.id=c.member_id JOIN packages p ON p.id=c.package_id
           WHERE c.locked=0 AND c.expires_at BETWEEN ? AND date(?, '+7 day')
           ORDER BY c.expires_at""",
        (today, today),
    )
    stats["recent_payments"] = records(
        """SELECT substr(paid_at,1,7) AS month,SUM(amount) AS revenue FROM payments
           WHERE status='Đã thanh toán' GROUP BY month ORDER BY month DESC LIMIT 6"""
    )
    stats["today_bookings"] = records(
        """SELECT b.booking_time,u.name AS member_name,t.name AS trainer_name,b.note,b.status
           FROM bookings b JOIN users u ON u.id=b.member_id JOIN trainers t ON t.id=b.trainer_id
           WHERE b.booking_date=? AND b.status!='Đã hủy' ORDER BY b.booking_time""",
        (today,),
    )
    return jsonify(stats=stats)


@app.errorhandler(sqlite3.IntegrityError)
def integrity_error(error):
    db().rollback()
    message = str(error)
    if "UNIQUE constraint failed" in message:
        return jsonify(error="Email, số điện thoại hoặc tên đã tồn tại."), 409
    if "FOREIGN KEY constraint failed" in message:
        return jsonify(error="Dữ liệu đang được sử dụng, không thể xóa."), 409
    return jsonify(error="Dữ liệu không hợp lệ."), 400


@app.errorhandler(400)
@app.errorhandler(401)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(415)
@app.errorhandler(413)
def http_error(error):
    return jsonify(error=error.description), error.code


if __name__ == "__main__":
    purge_expired_locked_cards()
    threading.Thread(
        target=expired_card_cleanup_worker,
        name="expired-card-cleanup",
        daemon=True,
    ).start()
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
