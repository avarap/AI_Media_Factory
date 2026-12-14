import unittest
from render import phase, frame, FONT, W, H
from PIL import ImageFont

class TimelineTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(phase(0), ('PREPARACION', 0, 0.0))
        self.assertEqual(phase(3), ('CURL DE BICEPS', 1, 0.0))
        self.assertEqual(phase(27), ('FIN', 6, 0.0))
    def test_reps_and_lift(self):
        for i in range(6):
            self.assertEqual(phase(3+4*i)[1], i+1)
            self.assertAlmostEqual(phase(5+4*i)[2], 1)
    def test_frame(self):
        fonts = {s: ImageFont.truetype(FONT, s) for s in (19,24,26,32,36,46)}
        a, b = frame(3, fonts), frame(5, fonts)
        self.assertEqual(a.size, (W,H))
        self.assertNotEqual(a.tobytes(), b.tobytes())

if __name__ == '__main__':
    unittest.main()
