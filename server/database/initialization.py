from contextlib import closing

from .connection import DATABASE_PATH, connect
from .schema import create_tables, migrate_schema
from .seed_data import seed_demo_data


def initialize() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        create_tables(db)
        migrate_schema(db)
        seed_demo_data(db)
