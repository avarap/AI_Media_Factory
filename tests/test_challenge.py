import unittest
from factory.short_jobs import templates, snapshot, ShortSelection


class ChecksTest(unittest.TestCase):
    def test_profile(self):
        r = snapshot(ShortSelection(template_id="wall-checks-v2"))
        self.assertIn(r["template_id"], [t["template_id"] for t in templates()])
        self.assertEqual(r["hud"], "universal")
        self.assertIsNone(r["config"]["voice"])

    def test_complete_reps(self):
        from factory.challenge import beat, phase, ENDS
        for end in ENDS:
            self.assertEqual(phase(end-42), .5)
            self.assertEqual(phase(end), 0)
        self.assertEqual(phase(287), 0)
        samples = beat(24000)
        self.assertEqual(len(samples), 288000)
        self.assertTrue(.1 < max(abs(samples)) < 1)
