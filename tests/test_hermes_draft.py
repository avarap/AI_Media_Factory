import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from factory.hermes_draft import generate, read, CONFIG


class DraftTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)
        self.task = json.loads(read(CONFIG / "short.json"))
        self.copy = {"hook": "¿Qué ritmo ves?", "hypothesis": "Medir retención"}
        self.file = self.state / (self.task["id"] + ".json")
        self.catalog = patch("factory.hermes_draft.urlopen", side_effect=lambda *a, **k:
                             io.BytesIO(b'{"squat":{"id":"squat","name":"Sentadilla"}}'))
        self.http = self.catalog.start()
        self.addCleanup(self.catalog.stop)

    def test_invalid_tasks_never_call_service(self):
        for change in ({"id": "../a"}, {"exercise": "invented"}, {"cmd": "run"},
                       {"format": "publish"}, {"style": "invalid"}):
            with self.assertRaises((ValueError, KeyError)):
                generate({**self.task, **change}, self.state)
        self.http.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "Linux lock")
    def test_recover_restart_and_conflict(self):
        model = Mock(side_effect=[subprocess.TimeoutExpired("a", 1), self.copy])
        result = generate(self.task, self.state, model)
        self.assertEqual(result["attempts"], 2)
        self.assertNotIn("request", result)
        self.assertEqual(generate(self.task, self.state, model), result)
        self.assertEqual(model.call_count, 2)
        with self.assertRaises(ValueError):
            generate(dict(self.task, style="HOOK"), self.state, model)

    @unittest.skipUnless(sys.platform == "linux", "Linux lock")
    def test_refuse_model_actions_and_bound_retries(self):
        model = Mock(return_value=dict(self.copy, status="READY"))
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                generate(self.task, self.state, model)
        self.assertEqual(model.call_count, 2)
        self.assertEqual(json.loads(read(self.file))["status"], "FAILED")

    @unittest.skipUnless(sys.platform == "linux", "Linux lock")
    def test_interrupted_and_busy(self):
        import fcntl
        with self.file.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with self.assertRaises(BlockingIOError):
                generate(self.task, self.state)
        with self.assertRaises(KeyboardInterrupt):
            generate(self.task, self.state, Mock(side_effect=KeyboardInterrupt))
        self.assertEqual(generate(self.task, self.state, Mock(return_value=self.copy))["attempts"], 2)

    @unittest.skipUnless(sys.platform == "linux", "Linux lock")
    def test_routine_uses_studio_contract(self):
        result = generate(dict(self.task, format="Routine"), self.state, Mock(return_value=self.copy))
        self.assertEqual(result["request"]["recipe"]["moves"], ["squat"])
        self.assertFalse(result["request"]["recipe"]["music"])
        timeline = result["timeline"]
        self.assertEqual(sum(block["seconds"] for block in timeline["blocks"]), timeline["duration"])
        self.assertTrue(timeline["speech"])

    @unittest.skipUnless(sys.platform == "linux", "Linux lock")
    def test_catalog_mismatch_blocks_inference(self):
        self.http.side_effect = lambda *a, **k: io.BytesIO(b"{}")
        model = Mock()
        with self.assertRaises(RuntimeError):
            generate(self.task, self.state, model)
        model.assert_not_called()
