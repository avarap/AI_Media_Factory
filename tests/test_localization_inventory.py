import os
import tempfile
import unittest
from pathlib import Path

from factory.localization_inventory import inventory


class InventoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.videos = self.root / "library"
        self.prod = self.root / "production"
        self.videos.mkdir()
        self.prod.mkdir()

    def put(self, root, name, content=b"test"):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        return p

    def stems(self, workspace):
        self.put(self.prod, workspace + "/music.wav", b"music")
        self.put(self.prod, workspace + "/chimes.wav", b"chimes")

    def test_exact_package_and_language_candidates(self):
        self.put(self.videos, "series/full/full.mp4", b"exact")
        self.put(self.videos, "series/full/full.es.srt", b"Spanish")
        self.put(self.videos, "series/full/desde-cero-full.en.srt")
        self.stems("batch/work/full")
        self.put(self.prod, "batch/work/full/package/full.mp4", b"exact")
        self.put(self.prod, "batch/work/full/voice.srt", b"Spanish")
        self.stems("unrelated/work/full")
        self.put(self.prod, "unrelated/work/full/package/full.mp4", b"wrong")
        row = inventory(self.videos, self.prod)["videos"][0]
        self.assertEqual(row["status"], "review_matched_assets")
        self.assertEqual(len(row["source_matches"]), 1)
        self.assertEqual(row["source_matches"][0]["evidence"], "identical_video_sha256")
        self.assertIn("en", row["localized_file_candidates"])
        self.assertFalse(row["publishable"])

    def test_srt_is_only_hint_and_ambiguity_is_not_resolved(self):
        self.put(self.videos, "full.mp4", b"final")
        self.put(self.videos, "full.es.srt", b"Spanish")
        for w in ("a", "b"):
            self.stems(w)
            self.put(self.prod, w + "/voice.srt", b"Spanish")
        row = inventory(self.videos, self.prod)["videos"][0]
        self.assertEqual(row["status"], "review_srt_matches")
        self.assertEqual(len(row["source_matches"]), 2)
        for w in ("a", "b"):
            self.put(self.prod, w + "/package/full.mp4", b"final")
        self.assertEqual(inventory(self.videos, self.prod)["videos"][0]["status"], "ambiguous_video_matches")

    def test_incomplete_and_no_matching_source(self):
        self.put(self.videos, "full.mp4", b"final")
        self.put(self.prod, "a/full.mp4", b"final")
        self.put(self.prod, "a/chimes.wav")
        self.assertEqual(inventory(self.videos, self.prod)["videos"][0]["status"], "missing_source_assets")
        self.put(self.videos, "other.mp4", b"other")
        self.assertEqual(inventory(self.videos, self.prod)["status_counts"],
                         {"missing_source_assets": 1, "no_matching_workspace": 1})

    def test_symlinks_not_followed(self):
        external = self.put(self.root, "external.mp4")
        os.symlink(external, self.videos / "linked.mp4")
        os.symlink(self.root, self.videos / "linked_dir")
        self.assertEqual(inventory(self.videos, self.prod)["video_count"], 0)

    def test_overlapping_roots_rejected(self):
        with self.assertRaises(ValueError):
            inventory(self.root, self.prod)
