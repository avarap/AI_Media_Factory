import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from channels.MuscleInFrames.longform import library, qa


class LongformTests(unittest.TestCase):
    def recipe(self, slug="fullbody"):
        path = Path(qa.__file__).parent / "recipes" / (slug + ".json")
        return json.loads(path.read_text(encoding="utf8"))

    def test_pilots(self):
        for slug, count in (("hombros", 50), ("fullbody", 62)):
            recipe = self.recipe(slug)
            qa.validate(recipe)
            self.assertEqual(len(recipe["speech"]), count)
            blocks = recipe["blocks"]
            self.assertEqual(sum(b["seconds"] for b in blocks), 900)
            self.assertEqual(
                sum(b["seconds"] == 40 and "•" in b["title"] for b in blocks), 8
            )

    def test_bridge_transition(self):
        blocks = self.recipe()["blocks"]
        index = next(i for i, block in enumerate(blocks) if block["scene"] == "bridge")
        self.assertEqual(blocks[index - 1]["scene"], "rest")
        self.assertEqual(blocks[index - 1]["seconds"], 40)
        self.assertEqual(sum(b["seconds"] for b in blocks[:index]), 770)

    def test_bad_timing(self):
        for delta in (-1, 2):
            recipe = self.recipe()
            recipe["blocks"][0]["seconds"] += delta
            with self.assertRaises(ValueError):
                qa.validate(recipe)
        recipe = self.recipe()
        recipe["speech"][1]["start"] = recipe["speech"][0]["start"]
        with self.assertRaises(ValueError):
            qa.validate(recipe)

    def test_library_integrity_and_no_overwrite(self):
        with (
            TemporaryDirectory() as tmp,
            patch.object(library, "mapping", return_value=[("source", "clip")]),
        ):
            src = Path(tmp)
            dest = src / "assets"
            (src / "source").write_bytes(b"synthetic")
            library.prepare(src, dest)
            library.verify(dest)
            with self.assertRaises(FileExistsError):
                library.prepare(src, dest)
            (dest / "clip").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                library.verify(dest)
