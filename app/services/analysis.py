import logging

from psycopg import Error as DatabaseError

from app.db import analyses
from app.db.connection import connect, transaction
from app.services.similarity import find_groups


logger = logging.getLogger(__name__)


class AnalysisFailed(Exception):
    def __init__(self, analysis_id: int) -> None:
        self.analysis_id = analysis_id
        super().__init__(f"Analysis {analysis_id} failed")


def run_analysis(dsn: str, threshold: float) -> int:
    with transaction(dsn) as conn:
        analysis_id, max_post_id = analyses.start(conn, threshold)

    try:
        with connect(dsn) as conn:
            texts = analyses.read_input(conn, max_post_id)

        groups = find_groups(texts, threshold)
        save_result(dsn, analysis_id, groups, len(texts))
        
    except Exception as error:
        logger.exception("Analysis %s failed", analysis_id)
        mark_failed(dsn, analysis_id)
        raise AnalysisFailed(analysis_id) from error

    return analysis_id


def save_result(dsn: str, analysis_id: int, groups: list[list[int]], input_count: int) -> None:
    
    matched_count = sum(len(group) for group in groups)
    unmatched_count = input_count - matched_count

    with transaction(dsn) as conn:
        for member_ids in groups:
            analyses.add_group(conn, analysis_id, member_ids)

        analyses.complete(conn, analysis_id, input_count, unmatched_count)


def mark_failed(dsn: str, analysis_id: int) -> None:
    try:
        with transaction(dsn) as conn:
            analyses.fail(conn, analysis_id)
    except DatabaseError:
        logger.exception("Could not save failure for analysis %s", analysis_id)


def recover_analyses(dsn: str) -> None:
    with transaction(dsn) as conn:
        analyses.fail_interrupted(conn)


def get_analysis(dsn: str, analysis_id: int) -> dict | None:
    from app import config

    with connect(dsn) as conn:
        result = analyses.get(conn, analysis_id)

        if result is not None and result["status"] == config.SUCCEEDED:
            result["groups"] = analyses.get_groups(conn, analysis_id)

    return result


def list_analyses(dsn: str, after_id: int, limit: int) -> tuple[list[dict], int | None]:
    with connect(dsn) as conn:
        rows = analyses.list_page(conn, after_id, limit + 1)

    items = rows[:limit]
    next_after_id = items[-1]["id"] if len(rows) > limit else None
    return items, next_after_id