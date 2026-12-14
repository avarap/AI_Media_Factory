import os
import unittest
from uuid import uuid4


@unittest.skipUnless(
    os.getenv("AMF_TEST_DATABASE_URL"), "requires a disposable PostgreSQL database"
)
class QueueTest(unittest.TestCase):
    def setUp(self):
        from factory import db

        self.db = db
        os.environ["DATABASE_URL"] = os.environ["AMF_TEST_DATABASE_URL"]
        with db.connection() as conn:
            name = conn.execute("SELECT current_database() AS name").fetchone()["name"]
            if name != "amf_test":
                raise RuntimeError(
                    "Test requires disposable database named amf_test, never projects"
                )
            conn.execute("TRUNCATE ai_media_factory.job_runs,ai_media_factory.jobs")

    def test_idempotent_enqueue_and_stale_lease(self):
        a = self.db.enqueue("test-demo-1")
        b = self.db.enqueue("test-demo-1")
        self.assertEqual(a["id"], b["id"])
        job = self.db.claim()
        self.assertIsNotNone(job)
        self.assertIsNone(self.db.claim())
        self.assertFalse(self.db.finish(job["id"], uuid4(), result={"ok": True}))
        self.assertTrue(
            self.db.finish(job["id"], job["lease_token"], result={"ok": True})
        )
        self.assertEqual(self.db.status(job["id"])["state"], "succeeded")

    def test_expired_lease(self):
        a = self.db.enqueue("test-demo-2")
        first = self.db.claim()
        with self.db.connection() as conn:
            conn.execute(
                "UPDATE ai_media_factory.jobs SET lease_until=now()-interval '1 second' WHERE id=%s",
                (a["id"],),
            )
        second = self.db.claim()
        self.assertEqual(second["id"], first["id"])
        self.assertNotEqual(second["lease_token"], first["lease_token"])
        self.assertFalse(
            self.db.finish(a["id"], first["lease_token"], result={"old": True})
        )
        self.assertTrue(
            self.db.finish(a["id"], second["lease_token"], result={"new": True})
        )

    @unittest.skipUnless(os.getenv("AMF_TEST_RUNTIME_URL"), "requires isolated runtime")
    def test_worker_with_runtime_role(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from factory import worker

        with (
            TemporaryDirectory() as output,
            patch.dict(
                os.environ, {"DATABASE_URL": os.environ["AMF_TEST_RUNTIME_URL"]}
            ),
            patch.object(worker, "ROOT", worker.Path(output)),
        ):
            with self.db.connection() as conn:
                row = conn.execute("""SELECT current_database() AS db, current_user AS role,
                    has_table_privilege('ai_media_factory.episodes','UPDATE') AS approval""").fetchone()
                self.assertEqual(
                    row, {"db": "amf_test", "role": "amf_runtime", "approval": False}
                )
            queued = self.db.enqueue("worker-test")
            job = self.db.claim()
            self.assertEqual(queued["id"], job["id"])
            result = worker.execute(job)
            self.assertGreater(result["bytes"], 0)
            self.assertEqual(result["editorial_state"], "DRAFT")
            self.assertFalse(result["publishable"])
            self.assertTrue(
                self.db.finish(job["id"], job["lease_token"], result=result)
            )

    def test_workout_queue(self):
        for recipe in ("fullbody", "hombros"):
            kind = "workout_" + recipe
            row = self.db.enqueue("test-workout-" + recipe, kind)
            job = self.db.claim()
            self.assertEqual(job["kind"], kind)
            self.assertEqual(job["id"], row["id"])
            self.assertGreater(
                (job["lease_until"] - job["updated_at"]).total_seconds(), 1050
            )
            self.assertTrue(
                self.db.finish(job["id"], job["lease_token"], result={"ok": True})
            )

    def test_custom_round_trip(self):
        recipe = {"title": "Mi rutina", "moves": ["row", "wall"]}
        first = self.db.enqueue("studio-demo-01", "workout_custom", recipe)
        self.assertEqual(self.db.claim()["recipe"], recipe)
        self.assertEqual(
            self.db.enqueue("studio-demo-01", "workout_custom", recipe)["id"],
            first["id"],
        )
