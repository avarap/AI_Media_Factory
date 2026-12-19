import io
import json
import unittest
import wave
from unittest.mock import patch, MagicMock

import numpy as np
from factory import vox
from factory.short_jobs import ShortSelection, snapshot


def wav(seconds=1, silent=False):
    data = io.BytesIO()
    with wave.open(data, "wb") as w:
        w.setparams((1, 2, 48000, 0, "NONE", ""))
        w.writeframes(np.full(int(seconds*48000), 0 if silent else 4000, "<i2").tobytes())
    return data.getvalue()


class VoxTest(unittest.TestCase):
    def config(self, lang):
        return snapshot(ShortSelection(template_id="challenge-v3", vox=lang))["config"]

    def test_tracks(self):
        for lang, name in (("es","Spanish"), ("en","English")):
            cfg = self.config(lang)
            profiles = json.dumps([dict(name=cfg["voice"], kind="design", id="abc")])
            with patch.object(vox, "request", side_effect=[profiles]+[wav()]*4) as req:
                samples, cues = vox.synth(cfg)
                self.assertEqual(len(samples), 13*48000)
                self.assertEqual(len(cues), 4)
                for idx, call in enumerate(req.call_args_list[1:]):
                    route, fields = call.args
                    self.assertEqual(route, "/generate")
                    self.assertEqual(fields["engine"], "voxcpm2")
                    self.assertEqual(fields["language"], name)
                    self.assertEqual(fields["profile_id"], "abc")
                    self.assertEqual(fields["text"], cues[idx][2])
                    self.assertNotIn("seed", fields)
                    if idx:
                        self.assertTrue(cues[idx][0] <= idx*3.5 < cues[idx][1])

    def test_invalid(self):
        for opts in [dict(exercise="squat"), dict(reps=4), dict(narration=False)]:
            with self.assertRaises(ValueError):
                ShortSelection(template_id="challenge-v3", vox="es", **opts)
        for data in (wav(silent=True), wav()[:-4]):
            with self.assertRaises(ValueError):
                vox.take(data)
        with patch.object(vox, "request", return_value=b"[]"):
            with self.assertRaises(ValueError):
                vox.profile_id("absent")
        with patch.object(vox, "profile_id", return_value="abc"), patch.object(vox, "request", return_value=wav(4)):
            with self.assertRaisesRegex(ValueError, "exceeds"):
                vox.synth(self.config("es"))

    def test_reject_dropped_or_redirect(self):
        for status, dropped in [(200, "1"), (302, "0"), (401, "0")]:
            conn = MagicMock()
            response = conn.getresponse.return_value
            response.status = status
            response.getheader.return_value = dropped
            with patch.object(vox.http.client, "HTTPConnection", return_value=conn), patch.object(vox, "TOKEN") as key:
                key.read_text.return_value = "dummy"
                with self.assertRaises(ValueError):
                    vox.request("/generate", {"text":"¡Una!"})
                conn.request.assert_called_once()
