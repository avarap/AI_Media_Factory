"""Offline wall renderer orchestration; no models or ffmpeg required."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / "factory/wall_short.py"


class WallFinalOnlyTest(unittest.TestCase):
    def test_final_only_skips_diagnostic(self):
        audio = types.ModuleType("longform.audio")
        audio.Kokoro = audio.ort = audio.stamp = None
        with patch.dict(sys.modules, {"longform.audio": audio,
                                      "numpy": types.ModuleType("numpy"),
                                      "PIL": types.SimpleNamespace(Image=None, ImageDraw=None, ImageFont=None)}):
            spec = importlib.util.spec_from_file_location("wall_test", SOURCE)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        cfg = {"source": "pilot", "exercise": "wall", "duration": 20, "fps": 24, "voice": "test"}
        draft = {"id": "pilot", "status": "DRAFT", "exercise": "wall"}
        streams = {"streams": [
            {"width": 1080, "height": 1920, "codec_name": "h264", "pix_fmt": "yuv420p",
             "nb_frames": "480", "duration": "20"},
            {"codec_name": "aac", "duration": "20"}]}
        with tempfile.TemporaryDirectory() as tmp:
            old = Path.cwd()
            try:
                os.chdir(tmp)
                with patch.object(sys, "argv", ["render.py", "--final-only"]), \
                     patch.dict(os.environ, {"WAIT_FOR_N8N": "0"}), \
                     patch.object(mod, "read", side_effect=[cfg, draft]), \
                     patch.object(mod, "voices", return_value=[]), \
                     patch.object(mod, "compose"), \
                     patch.object(mod, "digest", return_value="a"*64), \
                     patch.object(mod.sp, "run") as run, \
                     patch.object(mod.sp, "check_output", return_value=json.dumps(streams)):
                    mod.main()
                self.assertEqual(run.call_count, 2)
                self.assertIn("narration.wav", run.call_args_list[0].args[0])
                self.assertNotIn("test.wav", run.call_args_list[0].args[0])
                self.assertEqual(json.loads(Path("qa.json").read_text())["status"], "DRAFT")
            finally:
                os.chdir(old)


if __name__ == "__main__":
    unittest.main()
