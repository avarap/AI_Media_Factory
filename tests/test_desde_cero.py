import unittest

from channels.MuscleInFrames.editions.desde_cero.program import moves, plan, shorts


class DesdeCeroTest(unittest.TestCase):
    def timeline(self, key, duration, count):
        blocks, cues = plan(key)
        end = 0
        for start, length, *_ in blocks:
            self.assertEqual(start, end)
            end += length
        self.assertEqual(end, duration)
        self.assertEqual(len(cues), count)
        times = [t for t, _ in cues]
        self.assertEqual(times, sorted(set(times)))
        self.assertTrue(all(0 <= t < end and line.strip() for t, line in cues))
        return blocks

    def test_rounds(self):
        blocks = self.timeline("full", 900, 117)
        circuit = blocks[6:-1]
        self.assertEqual([b[1] for b in circuit], [36, 16, 8] * 12)
        self.assertEqual([b[2] for b in circuit[::3]], moves * 3)
        for preview, following in zip(circuit[2::3], blocks[9::3]):
            self.assertEqual(preview[2], following[2])

    def test_shorts(self):
        self.assertEqual(set(shorts), {"bajada", "apoyo", "cruce", "pausa"})
        for key in shorts:
            blocks = self.timeline(key, 28, 5)
            self.assertEqual([b[1] for b in blocks], [4, 8, 8, 8])
