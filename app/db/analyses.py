from psycopg import Connection

from app import config


def start(conn: Connection, threshold: float) -> tuple[int, int | None]:
    
    conn.execute(config.LOCK_POSTS_FOR_SNAPSHOT)
    row = conn.execute(config.GET_MAX_POST_ID).fetchone()
    max_post_id = row["max_post_id"]

    params = (threshold, config.RUNNING, max_post_id)
    analysis = conn.execute(config.INSERT_ANALYSIS, params).fetchone()
    
    return analysis["id"], max_post_id


def read_input(conn: Connection, max_post_id: int | None) -> list[tuple[int, str]]:
    if max_post_id is None:
        return []

    rows = conn.execute(config.GET_ANALYSIS_INPUT, (max_post_id,)).fetchall()
    
    return [(row["id"], row["text"]) for row in rows]


def add_group(conn: Connection, analysis_id: int, member_ids: list[int]):
    
    row = conn.execute(config.INSERT_GROUP, (analysis_id,)).fetchone()
    group_id = row["id"]
    members = [(group_id, post_id) for post_id in member_ids]

    with conn.cursor() as cursor:
        cursor.executemany(config.INSERT_GROUP_MEMBER, members)


def complete(conn: Connection, analysis_id: int, input_count: int, unmatched_count: int) :
    
    params = (config.SUCCEEDED, input_count, unmatched_count, analysis_id, config.RUNNING)
    cursor = conn.execute(config.COMPLETE_ANALYSIS, params)

    if cursor.rowcount != 1:
        raise RuntimeError(config.ANALYSIS_STATE_ERROR)


def fail(conn: Connection, analysis_id: int) -> None:
    
    params = (config.FAILED, config.ANALYSIS_FAILURE_MESSAGE, analysis_id, config.RUNNING)
    conn.execute(config.FAIL_ANALYSIS, params)


def fail_interrupted(conn: Connection) -> None:
    
    params = (config.FAILED, config.ANALYSIS_INTERRUPTED_MESSAGE, config.RUNNING)
    conn.execute(config.FAIL_INTERRUPTED_ANALYSES, params)


def get(conn: Connection, analysis_id: int) -> dict | None:
    
    return conn.execute(config.GET_ANALYSIS, (analysis_id,)).fetchone()


def get_groups(conn: Connection, analysis_id: int) -> list[dict]:
    
    return conn.execute(config.GET_ANALYSIS_GROUPS, (analysis_id,)).fetchall()


def list_page(conn: Connection, after_id: int, limit: int) -> list[dict]:
    
    return conn.execute(config.LIST_ANALYSES, (after_id, limit)).fetchall()