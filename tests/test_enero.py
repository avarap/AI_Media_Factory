import unittest

from channels.MuscleInFrames.editions.enero.series import plan, titles, shorts, groups


class JanuarySeriesTests(unittest.TestCase):
    def test_picture_and_narration_fit_each_programme(self):
        for key, title in titles.items():
            with self.subTest(key=key):
                self.assertLessEqual(len(title), 100)
                blocks, speech = plan(key)
                clock = 0
                for start, duration, *_ in blocks:
                    self.assertEqual(start, clock)
                    self.assertEqual(duration % 4, 0)
                    clock += duration
                self.assertEqual(clock, 32 if key in shorts else 900)
                cues = [int(t) for t, _ in speech]
                self.assertEqual(cues, sorted(set(cues)))
                self.assertLess(cues[-1], clock)

    def test_rounds_have_explicit_rest_and_preview(self):
        for key, moves in groups.items():
            blocks, _ = plan(key)
            circuit = blocks[6:-1]
            self.assertEqual([b[2] for b in circuit[::2]], moves * 3)
            for i in range(0, len(circuit), 2):
                work, rest = circuit[i:i+2]
                self.assertEqual((work[1], rest[1]), (36, 24))
                self.assertEqual(rest[2], blocks[6+i+2][2])
            self.assertEqual(circuit[0][0], 120)
            self.assertEqual(circuit[8][0], 360)
            self.assertEqual(blocks[-1][0], 840)
