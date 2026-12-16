import unittest

from channels.MuscleInFrames.blender.v3.validation.compare_v3 import cycle
from channels.MuscleInFrames.longform.visual import _cycle_frame


class MovementTimingTests(unittest.TestCase):
    def test_alternating_movements_use_both_sets_of_plates(self):
        frames = [_cycle_frame("bridge_march", i, 72) for i in range(96)]
        self.assertEqual(frames, cycle(True))
        self.assertEqual(frames[::24], [0, 24, 48, 72])

    def test_isometric_curl_matches_review_for_both_characters(self):
        frames = [_cycle_frame("iso_curl", i, 24) for i in range(96)]
        self.assertEqual(frames, cycle(False, isometric=True))
        self.assertEqual(frames[:24], list(range(24)))
        self.assertEqual(frames[24:72], [24] * 48)
        self.assertEqual(frames[72:], list(range(24, 0, -1)))

    def test_regular_cycles_keep_original_timing(self):
        for maximum in (24, 36):
            self.assertEqual(
                [_cycle_frame("squat", i, maximum) for i in (0, 24, 48, 72, 96)],
                [0, maximum // 2, maximum, maximum // 2, 0],
            )
        self.assertEqual(cycle(False)[:48], cycle(False)[48:])
        self.assertEqual(cycle(True)[48:], [n + 48 for n in cycle(False)[:48]])
