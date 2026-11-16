import secrets

from .connection import connect


def get_or_create_secret_key() -> str:
    connection = connect()
    try:
        connection.execute(
            "INSERT OR IGNORE INTO app_settings (key,value) VALUES (?,?)",
            ("flask_secret_key", secrets.token_hex(32)),
        )
        connection.commit()
        return connection.execute(
            "SELECT value FROM app_settings WHERE key=?",
            ("flask_secret_key",),
        ).fetchone()["value"]
    finally:
        connection.close()
