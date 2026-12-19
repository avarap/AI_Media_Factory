import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from factory import filebrowser as fb


class Filebrowser(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "MIF"
        self.folder = self.root / "Retos"
        self.folder.mkdir(parents=True)
        self.clip = self.folder / "Flexión.MP4"
        self.clip.write_bytes(b"clip")
        self.enterContext(patch.object(fb, "ROOT", self.root))
        self.enterContext(patch.object(fb, "_cache", {}))
        self.enterContext(patch.object(fb, "_index", {}))

    def test_companions(self):
        for name in ("Flexión.es.srt", "Flexión.en.M4A", "Flexión.es.vtt", "Otro.fr.wav"):
            (self.folder / name).write_bytes(b"test")
        (self.folder / "Flexión.de.srt").symlink_to(self.clip)
        (self.folder / "Flexión.fr.srt").touch()
        item, = fb.scan()["items"]
        self.assertEqual(item["tracks"], {"audio": ["EN"], "subs": ["ES"]})

    def test_inventory(self):
        for name in ("copy.mp4", ".hidden.mp4", "test.wav"):
            (self.root / name).write_bytes(b"clip" if name == "copy.mp4" else b"hidden")
        (self.root / "empty.mp4").touch()
        (self.root / ".private").mkdir()
        (self.root / ".private/a.mp4").write_bytes(b"secret")
        (self.root / "link.mp4").symlink_to(self.clip)
        with patch.object(fb.hashlib, "file_digest", wraps=fb.hashlib.file_digest) as digest:
            self.assertEqual(len(fb.scan()["items"]), 1)
            fb.scan()
            self.assertEqual(digest.call_count, 2)
        (self.root / "copy.mp4").unlink()
        item, = fb.scan()["items"]
        self.assertEqual(item["folder"], "Retos")
        self.clip.write_bytes(b"replaced")
        with self.assertRaises(FileNotFoundError):
            fb.video(item["id"])
        self.assertNotEqual(item["id"], fb.scan()["items"][0]["id"])
        self.clip.unlink()
        self.assertFalse(fb.scan()["items"])

    def test_symlink_swap(self):
        item, = fb.scan()["items"]
        self.folder.rename(self.root.parent / "outside")
        self.folder.symlink_to(self.root.parent / "outside")
        with self.assertRaises(OSError):
            fb.video(item["id"])
        self.assertFalse(fb.scan()["items"])
        self.root.rename(self.root.parent / "moved")
        self.assertFalse(fb.scan()["available"])

    @unittest.skipUnless(os.getenv("AMF_TEST_SERVICE"), "requires service packages")
    def test_api(self):
        from fastapi.testclient import TestClient
        from factory.api import app
        client = TestClient(app)
        url = "/v1/jobs/filebrowser/videos"
        self.assertEqual(client.get(url).status_code, 401)
        token = "x"*40
        headers = {"Authorization": "Bearer "+token}
        with patch.dict(os.environ, AMF_API_TOKEN=token):
            history = "/v1/jobs/productions/list"
            self.assertEqual(client.get(history).status_code, 401)
            with patch("factory.api.db.productions", return_value=[{"title":"Short"}]*51):
                self.assertEqual(len(client.get(history, headers=headers).json()), 51)
            item, = client.get(url, headers=headers).json()["items"]
            media = url + "/" + item["id"]
            self.assertEqual(client.get(media).status_code, 401)
            self.assertEqual(client.get(media, headers=headers).content, b"clip")
            self.assertEqual(client.get(url+"/invalid", headers=headers).status_code, 404)
