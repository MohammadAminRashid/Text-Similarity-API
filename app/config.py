GRAM_SIZE = 3
UNICODE_FORM = "NFC"
PERSIAN_LETTERS = str.maketrans({"ي": "ی", "ك": "ک"})

MIN_GROUP_SIZE = 2

DB_URL_ENV = "DATABASE_URL"
DB_TIMEOUT = 5

CREATE_POSTS = """
    CREATE TABLE IF NOT EXISTS posts (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        platform TEXT NOT NULL,
        external_id TEXT NOT NULL,
        text TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL,
        UNIQUE (platform, external_id)
    )
"""

LOCK_POSTS_FOR_BATCH = "LOCK TABLE posts IN SHARE ROW EXCLUSIVE MODE"

FIND_POST_BY_KEY = """
    SELECT id, text, created_at
    FROM posts
    WHERE platform = %s AND external_id = %s
"""

INSERT_POST = """
    INSERT INTO posts (platform, external_id, text, created_at)
    VALUES (%s, %s, %s, %s)
"""