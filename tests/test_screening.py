import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from factory import screening


class ScreeningTests(unittest.TestCase):
    def test_list_resolve_and_save_review(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "screening"
            reviews = Path(tmp) / "reviews" / "motion-reviews.json"
            root.mkdir()
            (root / "01-wall.mp4").write_bytes(b"mp4")
            (root / "all.mp4").write_bytes(b"ignore")

            with patch.dict(
                os.environ,
                {
                    "AMF_SCREENING_DIR": str(root),
                    "AMF_REVIEWS_FILE": str(reviews),
                },
            ):
                data = screening.list_clips()
                self.assertEqual(data["summary"]["total"], 1)
                self.assertEqual(data["items"][0]["id"], "01-wall")
                self.assertEqual(data["items"][0]["status"], "pending")
                self.assertIsNotNone(screening.resolve_video("01-wall.mp4"))
                self.assertIsNone(screening.resolve_video("../01-wall.mp4"))
                self.assertIsNone(screening.resolve_video("all.mp4"))

                saved = screening.save_review("01-wall", "needs_fix", "agarre oculto", ["manos", "invalid"])
                self.assertEqual(saved["item"]["status"], "needs_fix")
                self.assertEqual(saved["item"]["tags"], ["manos"])
                self.assertEqual(saved["item"]["note"], "agarre oculto")
                self.assertEqual(saved["summary"]["needs_fix"], 1)

                screening.save_review("01-wall", "approved", "ok")
                promoted = screening.promote_approved()
                self.assertEqual(promoted["count"], 1)
                self.assertTrue((reviews.parent / "final" / "01-wall.mp4").is_file())
                self.assertTrue((reviews.parent / "final-approved.json").is_file())
