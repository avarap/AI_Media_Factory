import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from factory.short_jobs import ShortSelection, snapshot, execute_short, sha, templates


class ShortTests(unittest.TestCase):
    def test_selection_is_immutable_and_allowlisted(self):
        r = snapshot(ShortSelection(template_id="wall-cta-v1"))
        self.assertEqual(r["hud"], "minimal")
        self.assertEqual(r["config"]["duration"], 12)
        self.assertEqual(templates()[0]["template_id"], r["template_id"])
        for bad in ("../wall", "unknown"):
            with self.assertRaises(ValueError):
                ShortSelection(template_id=bad)
        with self.assertRaises(ValueError):
            ShortSelection(template_id="wall-cta-v1", command="sh")

    def test_worker_returns_only_verified_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = {"id":uuid4(),"lease_token":uuid4(),
                   "recipe":snapshot(ShortSelection(template_id="wall-cta-v1"))}

            def render(args, cwd, **kw):
                self.assertEqual(args[-2:], ["factory.wall_short", "--final-only"])
                self.assertNotIn("DATABASE_URL", kw["env"])
                self.assertNotIn("WAIT_FOR_N8N", kw["env"])
                video, captions = cwd/"short.mp4", cwd/"captions.es.srt"
                video.write_bytes(b"simulated mp4")
                captions.write_text("test captions")
                (cwd/"qa.json").write_text(json.dumps({"status":"DRAFT",
                    "source":"wall-cta-v1","sha256":sha(video),"duration":12,
                    "frames":288,"recipe":sha(cwd/"recipe.json"),"captions":sha(captions)}))
            with patch("factory.short_jobs.subprocess.run", side_effect=render):
                r = execute_short(job, root)
            self.assertFalse(r["publishable"])
            self.assertEqual(r["editorial_state"], "DRAFT")
            self.assertIn("audio_license_not_verified", r["qa_blockers"])
            self.assertTrue((root/r["path"]).is_file())

    def test_rejects_tampered_snapshot_or_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = snapshot(ShortSelection(template_id="wall-cta-v1"))
            r["config"]["duration"] = 100
            with self.assertRaisesRegex(ValueError, "snapshot"):
                execute_short({"recipe":r}, Path(tmp))
            job = {"id":uuid4(),"lease_token":uuid4(),
                   "recipe":snapshot(ShortSelection(template_id="wall-cta-v1"))}
            def bad(args,cwd,**kw):
                (cwd/"short.mp4").write_bytes(b"video")
                (cwd/"qa.json").write_text(json.dumps({"status":"DRAFT","sha256":"0"*64}))
            with patch("factory.short_jobs.subprocess.run",side_effect=bad):
                with self.assertRaisesRegex(ValueError,"QA report"):
                    execute_short(job,Path(tmp))
