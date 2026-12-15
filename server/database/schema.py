import sqlite3


def create_tables(db: sqlite3.Connection) -> None:
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            phone TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('member', 'staff', 'manager')),
            gender TEXT NOT NULL DEFAULT '',
            birthdate TEXT NOT NULL DEFAULT '',
            address TEXT NOT NULL DEFAULT '',
            position TEXT NOT NULL DEFAULT '',
            active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            price INTEGER NOT NULL CHECK(price >= 0),
            duration_months INTEGER NOT NULL CHECK(duration_months > 0),
            description TEXT NOT NULL DEFAULT '',
            amenities TEXT NOT NULL DEFAULT '[]'
        );
        CREATE TABLE IF NOT EXISTS workout_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            personal_training_sessions INTEGER NOT NULL DEFAULT 0,
            group_classes TEXT NOT NULL DEFAULT 'Không',
            duration_months INTEGER NOT NULL DEFAULT 1,
            program TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            package_id INTEGER NOT NULL REFERENCES packages(id),
            staff_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            workout_plan_id INTEGER REFERENCES workout_plans(id) ON DELETE SET NULL,
            issued_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            locked INTEGER NOT NULL DEFAULT 0,
            lock_reason TEXT NOT NULL DEFAULT '',
            locked_at TEXT
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            card_id INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
            staff_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            paid_at TEXT NOT NULL,
            amount INTEGER NOT NULL CHECK(amount >= 0),
            method TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Đã thanh toán',
            payment_type TEXT NOT NULL DEFAULT 'Đăng ký',
            invoice_number TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS trainers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            specialty TEXT NOT NULL,
            schedule TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            package_id INTEGER REFERENCES packages(id),
            trainer_id INTEGER NOT NULL REFERENCES trainers(id),
            booking_date TEXT NOT NULL,
            booking_time TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Chờ xác nhận'
        );
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            package_id INTEGER REFERENCES packages(id) ON DELETE SET NULL,
            created_at TEXT NOT NULL,
            category TEXT NOT NULL,
            content TEXT NOT NULL,
            response TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Chưa phản hồi'
        );
        CREATE TABLE IF NOT EXISTS exercises (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            muscle_group TEXT NOT NULL,
            instructions TEXT NOT NULL DEFAULT '',
            video_url TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS password_reset_otps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            code_hash TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            consumed_at TEXT
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_password_reset_active_user
            ON password_reset_otps(user_id) WHERE consumed_at IS NULL;
        CREATE TABLE IF NOT EXISTS registration_otps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            code_hash TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            consumed_at TEXT
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_registration_active_contact
            ON registration_otps(email, phone) WHERE consumed_at IS NULL;
        """
    )


def migrate_schema(db: sqlite3.Connection) -> None:
    exercise_columns = {
        row["name"] for row in db.execute("PRAGMA table_info(exercises)").fetchall()
    }
    if "video_url" not in exercise_columns:
        db.execute("ALTER TABLE exercises ADD COLUMN video_url TEXT NOT NULL DEFAULT ''")
    card_columns = {row["name"] for row in db.execute("PRAGMA table_info(cards)").fetchall()}
    if "lock_reason" not in card_columns:
        db.execute("ALTER TABLE cards ADD COLUMN lock_reason TEXT NOT NULL DEFAULT ''")
    if "locked_at" not in card_columns:
        db.execute("ALTER TABLE cards ADD COLUMN locked_at TEXT")
    db.execute(
        """UPDATE cards SET lock_reason='Chờ thanh toán'
           WHERE locked=1 AND lock_reason=''
             AND id IN (SELECT card_id FROM payments WHERE status='Chờ thanh toán')"""
    )
    db.execute(
        """UPDATE cards SET lock_reason='Lý do khóa chưa được ghi nhận'
           WHERE locked=1 AND lock_reason=''"""
    )
    db.execute(
        "UPDATE cards SET locked_at=CURRENT_TIMESTAMP WHERE locked=1 AND locked_at IS NULL"
    )
    db.execute(
        "UPDATE trainers SET schedule='Cả ngày 6h-21h' WHERE schedule='Cả ngày'"
    )
    booking_columns = {row["name"] for row in db.execute("PRAGMA table_info(bookings)").fetchall()}
    if "package_id" not in booking_columns:
        db.execute("ALTER TABLE bookings ADD COLUMN package_id INTEGER REFERENCES packages(id)")
    feedback_columns = {
        row["name"] for row in db.execute("PRAGMA table_info(feedback)").fetchall()
    }
    if "response" not in feedback_columns:
        db.execute("ALTER TABLE feedback ADD COLUMN response TEXT NOT NULL DEFAULT ''")
