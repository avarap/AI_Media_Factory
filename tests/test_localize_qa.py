import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from channels.MuscleInFrames.longform.localize_qa import audit


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg needed")
class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.video = self.root / "video.mp4"
        self.run_ffmpeg("-f", "lavfi", "-i", "color=c=black:s=64x64:r=25:d=4",
                        "-c:v", "mpeg4", self.video)

    def run_ffmpeg(self, *args):
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", *map(str, args)],
                       check=True)

    def audio(self, name, seconds=4, volume=2):
        path = self.root / name
        self.run_ffmpeg("-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={seconds}",
                        "-af", f"volume={volume}", "-ac", "2", "-c:a", "aac", path)
        return path

    def test_valid(self):
        a = self.audio("good.m4a", volume=2)
        r = audit(self.video, a)
        self.assertTrue(r["technical_pass"], r)
        self.assertFalse(r["publishable"])
        self.assertEqual(len(r["file_sha256"]), 64)
        self.assertIn("stem_alignment_review", r["qa_blockers"])

    def test_one_second_mismatch(self):
        r = audit(self.video, self.audio("long.m4a", seconds=5))
        self.assertIn("timeline_mismatch", r["technical_failures"])
        self.assertFalse(r["technical_pass"])

    def test_quiet_audio(self):
        r = audit(self.video, self.audio("quiet.m4a", volume=.1))
        self.assertIn("loudness", r["technical_failures"])
        self.assertFalse(r["technical_pass"])

    def test_requires_video(self):
        a = self.audio("track.m4a")
        with self.assertRaises(ValueError):
            audit(a, a)
