import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app import config
from app.db import analyses
from app.db.connection import connect
from app.main import app


EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "inputs"
THRESHOLD = 0.6
PUBLISHED_AT = "2026-12-04T10:30:00Z"


class AnalysisApiTests(unittest.TestCase):
    
    def setUp(self):
        
        base_dsn = os.environ[config.DB_URL_ENV]
        schema_name = f"test_analysis_{uuid4().hex}"
        schema = sql.Identifier(schema_name)

        with connect(base_dsn) as conn:
            conn.execute(sql.SQL("CREATE SCHEMA {}").format(schema))

        self.addCleanup(self.drop_schema, base_dsn, schema)
        self.dsn = make_conninfo(base_dsn, options=f"-c search_path={schema_name}")

        self.enterContext(patch.dict(os.environ, {config.DB_URL_ENV: self.dsn}))
        self.client = self.enterContext(TestClient(app))


    def drop_schema(self, dsn, schema):
        
        with connect(dsn) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))


    def send_fixture(self, filename, expected_count):
        
        path = EXAMPLES_DIR / filename
        body = json.loads(path.read_text(encoding="utf-8"))

        response = self.client.post("/posts/batch", json=body)

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), {"inserted": expected_count, "duplicates": 0})


    def start_analysis(self, threshold=THRESHOLD):
        
        response = self.client.post("/analyses", json={"threshold": threshold})

        self.assertEqual(response.status_code, 201, response.text)
        result = response.json()
        self.assertEqual(result["status"], config.SUCCEEDED)

        return result["id"]


    def get_analysis(self, analysis_id):
        
        response = self.client.get(f"/analyses/{analysis_id}")

        self.assertEqual(response.status_code, 200, response.text)
        return response.json()


    def group_external_ids(self, result):
        
        response = self.client.get("/posts")
        self.assertEqual(response.status_code, 200, response.text)

        posts = response.json()["items"]
        external_ids = {post["id"]: post["external_id"] for post in posts}
        groups = []

        for group in result["groups"]:
            members = [external_ids[post_id] for post_id in group["member_ids"]]
            groups.append(sorted(members))

        return groups


    def test_analysis_keeps_its_result_after_new_posts_arrive(self):
        
        self.send_fixture("initial.json", expected_count=12)

        first_id = self.start_analysis()
        first_result = self.get_analysis(first_id)

        self.assertEqual(first_result["input_count"], 12)
        self.assertEqual(first_result["unmatched_count"], 4)
        self.assertCountEqual(
            self.group_external_ids(first_result),
            [
                ["en-a", "en-b", "en-c"],
                ["fa-a", "fa-b", "fa-c"],
                ["market-a", "market-b"],
            ],
        )

        self.send_fixture("late.json", expected_count=2)
        self.assertEqual(self.get_analysis(first_id), first_result)

        second_id = self.start_analysis()
        second_result = self.get_analysis(second_id)

        self.assertNotEqual(first_id, second_id)
        self.assertEqual(second_result["input_count"], 14)
        self.assertEqual(second_result["unmatched_count"], 4)
        self.assertCountEqual(
            self.group_external_ids(second_result),
            [
                ["en-a", "en-b", "en-c", "en-late"],
                ["fa-a", "fa-b", "fa-c", "fa-late"],
                ["market-a", "market-b"],
            ],
        )
        self.assertEqual(self.get_analysis(first_id), first_result)


    def test_failed_result_does_not_leave_groups(self):
        
        body = {
            "records": [
                {
                    "platform": "telegram",
                    "external_id": "rollback-a",
                    "text": "خبر تازه منتشر شد",
                    "created_at": PUBLISHED_AT,
                },
                {
                    "platform": "news",
                    "external_id": "rollback-b",
                    "text": "خبر تازه منتشر شد",
                    "created_at": PUBLISHED_AT,
                },
            ]
        }
        response = self.client.post("/posts/batch", json=body)
        self.assertEqual(response.status_code, 200, response.text)

        original_add_group = analyses.add_group

        def add_group_then_fail(conn, analysis_id, member_ids):
            original_add_group(conn, analysis_id, member_ids)
            raise RuntimeError("Simulated failure after group insert")

        with patch.object(analyses, "add_group", side_effect=add_group_then_fail):
            with self.assertLogs("app.services.analysis", level="ERROR"):
                response = self.client.post("/analyses", json={"threshold": THRESHOLD})

        self.assertEqual(response.status_code, 500, response.text)
        analysis_id = response.json()["detail"]["analysis_id"]
        result = self.get_analysis(analysis_id)

        self.assertEqual(result["status"], config.FAILED)
        self.assertEqual(result["error"], config.ANALYSIS_FAILURE_MESSAGE)
        self.assertNotIn("groups", result)

        with connect(self.dsn) as conn:
            saved_groups = analyses.get_groups(conn, analysis_id)

        self.assertEqual(saved_groups, [])

    def test_invalid_threshold_does_not_create_an_analysis(self):
        
        for threshold in (-0.1, 1.1):
            with self.subTest(threshold=threshold):
                response = self.client.post("/analyses", json={"threshold": threshold})
                self.assertEqual(response.status_code, 422, response.text)

        response = self.client.get("/analyses")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["items"], [])


    def test_empty_input_is_a_successful_analysis(self):
        
        analysis_id = self.start_analysis()
        result = self.get_analysis(analysis_id)

        self.assertEqual(result["status"], config.SUCCEEDED)
        self.assertEqual(result["input_count"], 0)
        self.assertEqual(result["unmatched_count"], 0)
        self.assertEqual(result["groups"], [])


    def test_analysis_list_returns_the_next_page(self):
        
        first_id = self.start_analysis(threshold=0.6)
        second_id = self.start_analysis(threshold=0.8)

        response = self.client.get("/analyses", params={"limit": 1})
        self.assertEqual(response.status_code, 200, response.text)
        first_page = response.json()

        self.assertEqual([item["id"] for item in first_page["items"]], [first_id])
        self.assertEqual(first_page["next_after_id"], first_id)

        response = self.client.get(
            "/analyses",
            params={"limit": 1, "after_id": first_page["next_after_id"]},
        )
        self.assertEqual(response.status_code, 200, response.text)
        second_page = response.json()

        self.assertEqual([item["id"] for item in second_page["items"]], [second_id])
        self.assertIsNone(second_page["next_after_id"])


    def test_unknown_analysis_returns_404(self):
        
        response = self.client.get("/analyses/1")

        self.assertEqual(response.status_code, 404, response.text)
        self.assertEqual(response.json()["detail"], config.ANALYSIS_NOT_FOUND)