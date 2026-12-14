import math
import unittest
from channels.MuscleInFrames.renderer.render import phase, frame, grip, ELBOW, FONT, W, H, FPS
from PIL import ImageFont

class TimelineTests(unittest.TestCase):
    def test_profile_arc(self):
        points = [grip(phase(3 + i / FPS)[2]) for i in range(4 * FPS + 1)]
        for x, y in points:
            self.assertAlmostEqual(math.dist(ELBOW, (x, y)), 147)
            self.assertGreater(x, ELBOW[0])
        for i in range(2 * FPS):
            self.assertGreater(points[i][1], points[i + 1][1])
            self.assertAlmostEqual(math.dist(points[i], points[-1-i]), 0)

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
