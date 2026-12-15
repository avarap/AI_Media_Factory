import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from factory import references


class ExerciseReferences(unittest.TestCase):
    def test_complete_mapping(self):
        rows = references.links()
        self.assertEqual(len(rows), 70)
        self.assertEqual(rows["heel_touch"]["id"], "0006")
        self.assertEqual(rows["seated_lateral"]["id"], "0396")
        self.assertEqual(rows["curl"]["id"], "0294")
        self.assertEqual(rows["side_plank"]["kind"], "variant")
        self.assertEqual(rows["self_curl"]["kind"], "partial")
        self.assertEqual(rows["self_curl"]["id"], "0294")
        for row in rows.values():
            self.assertRegex(row["id"], r"^\d{4}$")
            self.assertIn(row["kind"], {"match", "variant", "partial"})

    def test_pinned_local_text_and_exclusive_github_links(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(references, "BASE", Path(folder)):
            references._load.cache_clear()
            self.addCleanup(references._load.cache_clear)
            root = Path(folder)
            (root / "revision").write_text(references.REV)
            (root / "LICENSE").write_text("MIT test")
            (root / "NOTICE.md").write_text("Test media exception")
            keys = {m["id"] for m in references.links().values() if m["id"]}
            for i in range(1324):
                if len(keys) == 1324:
                    break
                keys.add(f"{i:04}")
            items = [
                dict(id=k, name="example", equipment="body weight", target="abs",
                     secondary_muscles=[], instruction_steps={"es":["uno"],"en":["one"]},
                     gif_url=f"videos/{k}-abc.gif", image="blocked")
                for k in sorted(keys)
            ]
            f = root / "exercises.json"
            f.write_text(json.dumps(items))
            with self.assertRaises(ValueError):
                references.index()
            with patch.object(references, "CHECKSUM", hashlib.sha256(f.read_bytes()).hexdigest()):
                self.assertEqual(len(references.index()["options"]), 1324)
                row = references.detail("0294")
                self.assertEqual(row["steps"]["es"], ["uno"])
                self.assertEqual(row["url"], references.SOURCE + "videos/0294-abc.gif")
                self.assertEqual(row["gif"], "https://raw.githubusercontent.com/avarap/exercises-dataset/"
                                 + references.REV + "/videos/0294-abc.gif")
                self.assertNotIn("image", row)
                self.assertIsNone(references.detail("../secret"))
            references._load.cache_clear()
            items[0]["gif_url"] = "https://example.org/foreign.gif"
            f.write_text(json.dumps(items))
            with patch.object(references, "CHECKSUM", hashlib.sha256(f.read_bytes()).hexdigest()):
                with self.assertRaises(ValueError):
                    references.index()
