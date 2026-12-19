import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("mif_installer", Path(__file__).resolve().parents[1] / "infra/n8n/install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallerTests(unittest.TestCase):
    def test_batch_is_manual_inactive_and_deterministic(self):
        batch = installer.batch()
        self.assertEqual(len(batch), 6)
        self.assertEqual(batch, installer.batch())
        self.assertTrue(all(w["active"] is False for _, w in batch))
        self.assertEqual(len({w["id"] for _, w in batch}), 6)

    def test_only_short(self):
        (filename, w), = installer.batch("vox-v1", shorts_only=True)
        self.assertEqual(filename, "10_dispatch_short.json")
        self.assertFalse(w["active"])
        self.assertTrue(w["name"].endswith("vox-v1"))

    def test_duplicate_name_or_id_stops(self):
        batch = installer.batch()
        w = batch[0][1]
        for old in ({"id": w["id"], "name": "old"}, {"id": "some-other-id", "name": w["name"]}):
            with self.assertRaisesRegex(ValueError, "no overwrite"):
                installer.check_new(installer.index([old]), batch)

    def test_revision_import_is_separate_and_collision_safe(self):
        old = installer.batch()
        new = installer.batch("20261218-r2")
        self.assertEqual(len(new), 6)
        self.assertEqual(new, installer.batch("20261218-r2"))
        self.assertTrue(all(w["name"].endswith(" · 20261218-r2") for _, w in new))
        self.assertTrue(all(not n.get("credentials") for _, w in new for n in w["nodes"]))
        before = installer.index([w for _, w in old])
        installer.check_new(before, new)
        after = installer.index([w for _, w in old + new])
        installer.verify(before, after, new)
        with self.assertRaisesRegex(ValueError, "no overwrite"):
            installer.check_new(after, new)
        for invalid in ("", "a/b", "-x", "a" * 33):
            with self.assertRaisesRegex(ValueError, "Invalid revision"):
                installer.batch(invalid)

    def test_verify_preserves_existing_and_inactive(self):
        batch = installer.batch()
        prev = {"id": "existing", "name": "operator", "active": True, "nodes": [], "connections": {}}
        before = installer.index([prev])
        after = installer.index([prev, *[w for _, w in batch]])
        installer.verify(before, after, batch)
        with self.assertRaises(ValueError):
            installer.verify(before, {**after, "existing": {**prev, "active": False}}, batch)
        id_ = batch[0][1]["id"]
        with self.assertRaises(ValueError):
            installer.verify(before, {**after, id_: {**after[id_], "active": True}}, batch)


if __name__ == "__main__":
    unittest.main()
