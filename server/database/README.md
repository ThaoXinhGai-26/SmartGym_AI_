# Database package

This package separates SQLite setup and seed data by responsibility. It contains functions rather than database model classes.

| Module | Responsibility |
| --- | --- |
| `connection.py` | Defines `DATABASE_PATH`; `connect()` opens SQLite connections with row access and foreign keys enabled. |
| `schema.py` | `create_tables(db)` creates tables; `migrate_schema(db)` updates older database schemas and their existing data. |
| `seed_data.py` | `seed_demo_data(db)` inserts demo accounts and sample gym data only when the users table is empty. |
| `initialization.py` | `initialize()` runs table creation, migrations, and demo seeding in one transaction, then closes the connection. |
| `settings.py` | `get_or_create_secret_key()` creates or retrieves the stable Flask secret key stored in `app_settings`. |
| `__init__.py` | Exposes the package API: `connect`, `initialize`, `get_or_create_secret_key`, and `DATABASE_PATH`. |

Application code can keep importing the public API with:

```python
from database import connect, get_or_create_secret_key, initialize
```
