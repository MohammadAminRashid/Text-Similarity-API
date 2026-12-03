import os
import unittest
from datetime import datetime, timezone
from uuid import uuid4

from psycopg import sql
from psycopg.conninfo import make_conninfo

from app import config
from app.db import posts
from app.db.connection import connect, initialize
from app.services.posts import BatchResult, PostConflict, PostInput, save_batch


class SaveBatchTests(unittest.TestCase):
    
    def setUp(self):
        
        base_dsn = os.environ[config.DB_URL_ENV]
        schema_name = f"test_posts_{uuid4().hex}"
        schema = sql.Identifier(schema_name)

        with connect(base_dsn) as conn:
            conn.execute(sql.SQL("CREATE SCHEMA {}").format(schema))

        self.addCleanup(self.drop_schema, base_dsn, schema)
        self.dsn = make_conninfo(base_dsn, options=f"-c search_path={schema_name}")
        
        initialize(self.dsn)

        self.published_at = datetime.now(timezone.utc)
        self.original = PostInput("telegram", "post_1", "باران شدید", self.published_at)

    def drop_schema(self, dsn, schema):
        with connect(dsn) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))

    def test_inserts_a_new_record(self):
        
        result = save_batch(self.dsn, [self.original])

        self.assertEqual(result, BatchResult(inserted=1, duplicates=0))
        with connect(self.dsn) as conn:
            saved = posts.find_by_key(conn, "telegram", "post_1")

        self.assertIsNotNone(saved)
        self.assertEqual(saved["text"], "باران شدید")

    def test_sending_the_same_record_twice_counts_a_duplicate(self):
        
        save_batch(self.dsn, [self.original])

        result = save_batch(self.dsn, [self.original])

        self.assertEqual(result, BatchResult(inserted=0, duplicates=1))

    def test_conflict_rolls_back_the_whole_batch(self):
        
        save_batch(self.dsn, [self.original])
        new_post = PostInput("telegram", "post_2", "خبر تازه", self.published_at)
        conflict = PostInput("telegram", "post_1", "متن تغییر کرده", self.published_at)

        with self.assertRaises(PostConflict):
            save_batch(self.dsn, [new_post, conflict])

        with connect(self.dsn) as conn:
            new_record = posts.find_by_key(conn, "telegram", "post_2")
            original_record = posts.find_by_key(conn, "telegram", "post_1")

        self.assertIsNone(new_record)
        self.assertIsNotNone(original_record)
        self.assertEqual(original_record["text"], "باران شدید")