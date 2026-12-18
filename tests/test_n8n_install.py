import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("mif_installer", Path(__file__).resolve().parents[1] / "infra/n8n/install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallerTests(unittest.TestCase):
    def test_batch_is_manual_inactive_and_deterministic(self):
        batch = installer.batch()
        self.assertEqual(len(batch), 4)
        self.assertEqual(batch, installer.batch())
        self.assertTrue(all(w["active"] is False for _, w in batch))
        self.assertEqual(len({w["id"] for _, w in batch}), 4)

    def test_duplicate_name_or_id_stops(self):
        batch = installer.batch()
        w = batch[0][1]
        for old in ({"id": w["id"], "name": "old"}, {"id": "some-other-id", "name": w["name"]}):
            with self.assertRaisesRegex(ValueError, "no overwrite"):
                installer.check_new(installer.index([old]), batch)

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
