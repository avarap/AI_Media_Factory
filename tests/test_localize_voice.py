import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from channels.MuscleInFrames.longform.localize_voice import render, RATE


class FakeTTS:
    def __init__(self, frames):
        self.frames = frames

    def create(self, text, voice, lang, speed):
        assert lang == "en-us" and voice == "af_heart"
        return np.full(self.frames, .1, dtype="float32"), RATE


class LocalizedVoiceTest(unittest.TestCase):
    def plan(self):
        return {"schema_version": 1, "status": "DRAFT", "locale": "en",
                "duration_seconds": 2, "cues": [
                    {"id": "1", "start_ms": 500, "end_ms": 1000, "text": "Start slowly."}]}

    def test_alignment_and_duration(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "voice.en.wav"
            render(self.plan(), d, output, "af_heart", lambda _: FakeTTS(6000))
            with wave.open(str(output), "rb") as w:
                self.assertEqual(w.getnframes(), RATE * 2)
                frames = np.frombuffer(w.readframes(RATE * 2), dtype="<i2")
                self.assertTrue(np.all(frames[:12000] == 0))
                self.assertTrue(np.all(frames[12000:18000] > 0))
                self.assertTrue(np.all(frames[18000:] == 0))
            with self.assertRaises(FileExistsError):
                render(self.plan(), d, output, "af_heart", lambda _: FakeTTS(6000))

    def test_overlong_cue_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "voice.en.wav"
            with self.assertRaisesRegex(ValueError, "exceeds slot"):
                render(self.plan(), d, output, "af_heart", lambda _: FakeTTS(13000))
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
