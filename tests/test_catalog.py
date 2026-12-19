import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from factory import catalog, screening


class CatalogAndAutoPromoteTests(unittest.TestCase):
    def test_auto_promote_and_dynamic_catalog(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "screening"
            reviews = Path(tmp) / "reviews" / "motion-reviews.json"
            root.mkdir()
            (root / "19-curl.mp4").write_bytes(b"mp4")

            with patch.dict(
                os.environ,
                {
                    "AMF_SCREENING_DIR": str(root),
                    "AMF_REVIEWS_FILE": str(reviews),
                },
            ):
                res = screening.save_review("19-curl", "approved", "ok")
                self.assertEqual(res["final"]["count"], 1)
                self.assertTrue((reviews.parent / "final" / "19-curl.mp4").is_file())
                self.assertTrue((reviews.parent / "final-approved.json").is_file())

                approved = catalog.approved_moves()
                self.assertIn("curl", approved)
                self.assertIn("squat", approved)

    @unittest.skipUnless(
        os.getenv("AMF_TEST_SERVICE"), "requires service dependencies"
    )
    def test_dynamic_routine_compilation(self):
        from factory import routines

        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "screening"
            reviews = Path(tmp) / "reviews" / "motion-reviews.json"
            root.mkdir()
            (root / "19-curl.mp4").write_bytes(b"mp4")
            with patch.dict(
                os.environ,
                {
                    "AMF_SCREENING_DIR": str(root),
                    "AMF_REVIEWS_FILE": str(reviews),
                },
            ):
                screening.save_review("19-curl", "approved", "ok")
                r = routines.Routine(title="Brazos", moves=["curl", "squat"])
                plan = routines.compile_routine(r)
                blocks, speech = plan["blocks"], plan["speech"]
                self.assertTrue(any(b["scene"] == "curl" for b in blocks))
                self.assertTrue(any("Curl de bíceps" in s["text"] for s in speech))
