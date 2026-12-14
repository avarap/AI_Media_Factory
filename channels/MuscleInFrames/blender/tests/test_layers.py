import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from blender.v3.audio.mix import export
from blender.v3.composition.plates import plate
from blender.v3.composition.timeline import moment


class Layers(unittest.TestCase):
    def test_six_cycles(self):
        ticks = [moment(i) for i in range(720)]
        self.assertEqual([x.phase for x in ticks].count("ready"), 72)
        self.assertEqual([x.phase for x in ticks].count("rest"), 72)
        for rep in range(6):
            start = 72 + 96 * rep
            cycle = ticks[start : start + 96]
            self.assertEqual(
                [t.pose for t in cycle], list(range(49)) + list(range(47, 0, -1))
            )
            self.assertTrue(all(t.rep == rep + 1 for t in cycle))
        self.assertEqual((ticks[0].remaining, ticks[-1].remaining), (30, 1))
        with self.assertRaises(ValueError):
            moment(720)

    def test_missing_credit(self):
        with self.assertRaisesRegex(ValueError, "attribution"):
            export(
                Path("silent"), Path("voice"), Path("draft.mp4"), "eng", Path("track")
            )

    def test_empty_detail_is_not_silently_accepted(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            im = Image.new("RGBA", (1080, 1080))
            im.putpixel((540, 540), (250, 75, 25, 255))
            im.save(root / "body00.png")
            Image.new("RGBA", (384, 384)).save(root / "hand00.png")
            with self.assertRaisesRegex(ValueError, "detail"):
                plate(root, 0, "sand", True)
            warm, cool = [plate(root, 0, p, False) for p in ["sand", "slate"]]
            self.assertEqual(warm.getpixel((540, 540)), cool.getpixel((540, 540)))
            self.assertNotEqual(warm.getpixel((0, 0)), cool.getpixel((0, 0)))
