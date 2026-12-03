from datetime import datetime

from psycopg import Connection

from app import config


def lock_for_batch(conn: Connection) -> None:
    conn.execute(config.LOCK_POSTS_FOR_BATCH)


def find_by_key(conn: Connection, platform: str, external_id: str) -> dict | None:
    return conn.execute(config.FIND_POST_BY_KEY, (platform, external_id)).fetchone()


def insert(conn: Connection, platform: str, external_id: str, text: str, created_at: datetime) -> None:
    conn.execute(config.INSERT_POST, (platform, external_id, text, created_at))