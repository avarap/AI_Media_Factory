import json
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
        for wrong_duration in (3, 6):
            with self.assertRaisesRegex(ValueError, "reference video"):
                package({**self.plan, "duration_seconds": wrong_duration},
                        self.root, "af_heart", video, self.srt,
                        music, chimes, out, tts_factory=lambda _: FakeTTS())
            self.assertFalse(out.exists())
        # A cue from the original SRT outside the actual video must never be clipped.
        long_srt = self.root / "long.srt"
        long_srt.write_text("1\n00:00:04,000 --> 00:00:04,800\nHola\n")
        invalid = {**self.plan, "duration_seconds": 5,
                   "cues": [{"id": "1", "start_ms": 4000, "end_ms": 4800, "text": "Hi"}]}
        with self.assertRaisesRegex(ValueError, "Invalid cue timing"):
            package(invalid, self.root, "af_heart", video, long_srt,
                    music, chimes, out, tts_factory=lambda _: FakeTTS())
        self.assertFalse(out.exists())
        padded_plan = {**self.plan, "duration_seconds": 5}
        result = package(padded_plan, self.root, "af_heart", video, self.srt,
                         music, chimes, out, tts_factory=lambda _: FakeTTS())
        self.assertFalse(result["publishable"])
        self.assertEqual(result["state"], "DRAFT")
        self.assertEqual(result["requested_duration_seconds"], 5)
        self.assertEqual(result["reference_duration_seconds"], 4)
        self.assertEqual(result["duration_adjustment_seconds"], -1)
        self.assertEqual(json.loads((out/"voice.en.fit.json").read_text())["duration_seconds"], 4)
        self.assertEqual(padded_plan["duration_seconds"], 5)
        self.assertEqual(result["qa_blockers"],
                         ["human_review", "rights_review", "stem_alignment_review"])
        # If speech itself exceeds its (now shorter) slot, reject rather than cut it.
        class LongTTS:
            def create(self, *args, **kwargs):
                return np.full(48000, .1, dtype="float32"), 24000
        rejected = self.root / "speech-overrun"
        with self.assertRaisesRegex(ValueError, "exceeds slot"):
            package(padded_plan, self.root, "af_heart", video, self.srt,
                    music, chimes, rejected, tts_factory=lambda _: LongTTS())
        self.assertFalse((rejected/"audio.en.m4a").exists())
        self.assertAlmostEqual(probe(out/"audio.en.m4a"), 4, places=1)
        with self.assertRaises(FileExistsError):
            package(self.plan, self.root, "af_heart", video, self.srt,
                    music, chimes, out, tts_factory=lambda _: FakeTTS())
