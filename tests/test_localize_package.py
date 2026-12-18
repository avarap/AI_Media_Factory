import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
import numpy as np

from channels.MuscleInFrames.longform.localize_package import fit_plan, package, probe


class FakeTTS:
    def create(self, *args, **kwargs):
        t = np.arange(24000) / 24000
        return (.18 * np.sin(2 * np.pi * 440 * t)).astype("float32"), 24000


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.srt = self.root / "source.srt"
        self.srt.write_text("1\n00:00:00,000 --> 00:00:00,800\nHola\n\n2\n00:00:02,000 --> 00:00:02,800\nAdios\n")
        self.plan = {"schema_version": 1, "locale": "en", "status": "DRAFT",
                     "duration_seconds": 4, "cues": [
                         {"id": "1", "start_ms": 0, "end_ms": 800, "text": "Hi"},
                         {"id": "2", "start_ms": 2000, "end_ms": 2800, "text": "Bye"}]}

    def test_fit(self):
        fit = fit_plan(self.plan, self.srt)
        self.assertEqual(fit["cues"][0]["end_ms"], 1750)
        self.assertEqual(self.plan["cues"][0]["end_ms"], 800)
        self.assertEqual(fit["cues"][1]["start_ms"], 2000)
        self.plan["cues"][1]["start_ms"] = 2100
        with self.assertRaises(ValueError):
            fit_plan(self.plan, self.srt)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg needed")
    def test_real_mix(self):
        def wav(name, amplitude):
            p = self.root / name
            t = np.arange(96000) / 24000
            with wave.open(str(p), "wb") as w:
                w.setparams((1, 2, 24000, 0, "NONE", ""))
                w.writeframes((amplitude * 32000 * np.sin(2*np.pi*220*t)).astype("<i2").tobytes())
            return p
        video = self.root / "reference.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "color=c=black:s=64x64:r=25:d=4", "-c:v", "mpeg4", str(video)],
                       check=True)
        music, chimes = wav("music.wav", .08), wav("chimes.wav", .02)
        out = self.root / "out"
        wrong_plan = {**self.plan, "duration_seconds": 5}
        with self.assertRaisesRegex(ValueError, "reference video"):
            package(wrong_plan, self.root, "af_heart", video, self.srt,
                    music, chimes, out, tts_factory=lambda _: FakeTTS())
        self.assertFalse(out.exists())
        result = package(self.plan, self.root, "af_heart", video, self.srt,
                         music, chimes, out, tts_factory=lambda _: FakeTTS())
        self.assertFalse(result["publishable"])
        self.assertEqual(result["state"], "DRAFT")
        self.assertAlmostEqual(probe(out/"audio.en.m4a"), 4, places=1)
        with self.assertRaises(FileExistsError):
            package(self.plan, self.root, "af_heart", video, self.srt,
                    music, chimes, out, tts_factory=lambda _: FakeTTS())

