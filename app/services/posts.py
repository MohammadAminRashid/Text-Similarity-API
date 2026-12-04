from dataclasses import dataclass
from datetime import datetime

from app.db import posts
from app.db.connection import connect, transaction


@dataclass(frozen=True)
class PostInput:
    platform: str
    external_id: str
    text: str
    created_at: datetime


@dataclass(frozen=True)
class BatchResult:
    inserted: int
    duplicates: int


class PostConflict(Exception):
    
    def __init__(self, record: PostInput) -> None:
        
        self.platform = record.platform
        self.external_id = record.external_id
        super().__init__(f"{self.platform}/{self.external_id}")



def save_batch(dsn: str, records: list[PostInput]) -> BatchResult:
    inserted = 0

    with transaction(dsn) as conn:
        posts.lock_for_batch(conn)

        for r in records:
            saved = posts.find_by_key(conn, r.platform, r.external_id)

            if saved is None:
                
                posts.insert(conn, r.platform, r.external_id, r.text, r.created_at)
                inserted += 1
                continue

            if saved["text"] != r.text or saved["created_at"] != r.created_at:
                raise PostConflict(r)

    return BatchResult(inserted=inserted, duplicates=len(records) - inserted)



def get_post(dsn: str, post_id: int) -> dict | None:
    
    with connect(dsn) as conn:
        return posts.get(conn, post_id)



def list_posts(dsn: str, after_id: int, limit: int, platform: str|None, since: datetime|None, until: datetime|None) -> tuple[list[dict], int|None]:
    
    with connect(dsn) as conn:
        rows = posts.list_page(conn, after_id, limit + 1, platform, since, until)

    items = rows[:limit]
    
    if len(rows) > limit:
       next_after_id = items[-1]["id"]
    else:
       next_after_id = None
       
    return items, next_after_id