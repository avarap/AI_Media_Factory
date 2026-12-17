import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from factory import worker
except ModuleNotFoundError as exc:
    if exc.name != "psycopg":
        raise
    worker = None


@unittest.skipIf(worker is None, "service dependencies unavailable")
class WorkerDraftQATests(unittest.TestCase):
    def test_draft_evidence(self):
        for captions in (b"captions", b"changed", b"", None):
            with self.subTest(captions=captions), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                folder = root / "1" / "lease"
                folder.mkdir(parents=True)
                video = b"fixture video"
                digest = hashlib.sha256(video).hexdigest()
                (folder / "workout.mp4").write_bytes(video)
                if captions is not None:
                    (folder / "voice.srt").write_bytes(captions)
                (folder / "manifest.json").write_text(json.dumps({
                    "state": "DRAFT",
                    "recipe": "fullbody",
                    "file_sha256": digest,
                    "elapsed_seconds": 1,
                    "captions_sha256": hashlib.sha256(b"captions").hexdigest(),
                    "human_approved_hash": digest,
                    "technique_reviewed_hash": digest,
                    "audio_license_status": "verified",
                    "audio_license_ref": "untrusted",
                }))
                with patch.object(worker, "ROOT", root), patch.object(worker.subprocess, "run"):
                    result = worker.execute({"kind": "workout_fullbody", "id": 1, "lease_token": "lease"})
                self.assertEqual(result["editorial_state"], "DRAFT")
                self.assertIs(result["publishable"], False)
                self.assertIn("human_approval_hash_mismatch", result["qa_blockers"])
                self.assertIn("technique_review_hash_mismatch", result["qa_blockers"])
                self.assertIn("audio_license_not_verified", result["qa_blockers"])
                self.assertEqual("missing_subtitles" in result["qa_blockers"], captions != b"captions")
