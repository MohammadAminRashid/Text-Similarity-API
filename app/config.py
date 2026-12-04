GRAM_SIZE = 3
UNICODE_FORM = "NFC"
PERSIAN_LETTERS = str.maketrans({"ي": "ی", "ك": "ک"})

MIN_GROUP_SIZE = 2
###########################################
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

##########################################

APP_TITLE = "Text Similarity API"
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
MAX_POST_ID = 2**63 - 1

GET_POST = """
    SELECT id, platform, external_id, text, created_at
    FROM posts
    WHERE id = %s
"""

LIST_POSTS = """
    SELECT id, platform, external_id, text, created_at
    FROM posts
    WHERE id > %(after_id)s
      AND (%(platform)s::text IS NULL OR platform = %(platform)s)
      AND (%(since)s::timestamptz IS NULL OR created_at >= %(since)s)
      AND (%(until)s::timestamptz IS NULL OR created_at < %(until)s)
    ORDER BY id
    LIMIT %(limit)s
"""


####################################################

MIN_THRESHOLD = 0.0
MAX_THRESHOLD = 1.0
MAX_ANALYSIS_ID = 2**63 - 1

RUNNING = "running"
SUCCEEDED = "succeeded"
FAILED = "failed"

ANALYSIS_FAILURE_MESSAGE = "Analysis could not be completed"
ANALYSIS_INTERRUPTED_MESSAGE = "Analysis interrupted by an application restart"
ANALYSIS_STATE_ERROR = "Only a running analysis can be completed"
ANALYSIS_NOT_FOUND = "Analysis not found"

CREATE_ANALYSIS_TABLES = """
    CREATE TABLE IF NOT EXISTS analyses (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        threshold DOUBLE PRECISION NOT NULL CHECK (threshold BETWEEN 0 AND 1),
        status TEXT NOT NULL CHECK (status IN ('running', 'succeeded', 'failed')),
        max_post_id BIGINT REFERENCES posts (id),
        started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
        finished_at TIMESTAMPTZ,
        input_count BIGINT CHECK (input_count >= 0),
        unmatched_count BIGINT CHECK (unmatched_count BETWEEN 0 AND input_count),
        error TEXT
    );

    CREATE TABLE IF NOT EXISTS groups (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        analysis_id BIGINT NOT NULL REFERENCES analyses (id)
    );

    CREATE INDEX IF NOT EXISTS groups_analysis_id ON groups (analysis_id);

    CREATE TABLE IF NOT EXISTS group_members (
        group_id BIGINT NOT NULL REFERENCES groups (id),
        post_id BIGINT NOT NULL REFERENCES posts (id),
        PRIMARY KEY (group_id, post_id)
    );
"""

LOCK_POSTS_FOR_SNAPSHOT = "LOCK TABLE posts IN SHARE MODE"
GET_MAX_POST_ID = "SELECT MAX(id) AS max_post_id FROM posts"

INSERT_ANALYSIS = """
    INSERT INTO analyses (threshold, status, max_post_id)
    VALUES (%s, %s, %s)
    RETURNING id
"""

GET_ANALYSIS_INPUT = """
    SELECT id, text
    FROM posts
    WHERE id <= %s
    ORDER BY id
"""

INSERT_GROUP = "INSERT INTO groups (analysis_id) VALUES (%s) RETURNING id"
INSERT_GROUP_MEMBER = "INSERT INTO group_members (group_id, post_id) VALUES (%s, %s)"

COMPLETE_ANALYSIS = """
    UPDATE analyses
    SET status = %s,
        finished_at = CURRENT_TIMESTAMP,
        input_count = %s,
        unmatched_count = %s
    WHERE id = %s AND status = %s
"""

FAIL_ANALYSIS = """
    UPDATE analyses
    SET status = %s, finished_at = CURRENT_TIMESTAMP, error = %s
    WHERE id = %s AND status = %s
"""

FAIL_INTERRUPTED_ANALYSES = """
    UPDATE analyses
    SET status = %s, finished_at = CURRENT_TIMESTAMP, error = %s
    WHERE status = %s
"""

GET_ANALYSIS = """
    SELECT id, threshold, status, started_at, finished_at, input_count, unmatched_count, error
    FROM analyses
    WHERE id = %s
"""

GET_ANALYSIS_GROUPS = """
    SELECT groups.id, array_agg(group_members.post_id ORDER BY group_members.post_id) AS member_ids
    FROM groups
    JOIN group_members ON group_members.group_id = groups.id
    WHERE groups.analysis_id = %s
    GROUP BY groups.id
    ORDER BY groups.id
"""

LIST_ANALYSES = """
    SELECT id, threshold, status, started_at, finished_at
    FROM analyses
    WHERE id > %s
    ORDER BY id
    LIMIT %s
"""