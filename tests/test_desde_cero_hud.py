import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CHANNEL = ROOT / "channels/MuscleInFrames"
with patch.object(sys, "path", [str(CHANNEL/"editions/desde_cero"),
                               str(CHANNEL/"editions/enero"), str(CHANNEL), *sys.path]):
    with patch.dict(sys.modules):
        # These historical scripts use top-level sibling imports; isolate them.
        for name in ("film", "picture", "program", "series"):
            sys.modules.pop(name, None)
        import film
        from program import plan


class MinimalHUDTest(unittest.TestCase):
    def test_all_phases(self):
        blocks, _ = plan("full")
        for _, _, _, phase, _ in blocks:
            label = film.minimal_phase(phase)
            self.assertFalse(any(c.isalpha() for c in label), label)
        self.assertNotEqual(film.minimal_phase("DESCANSO"), film.minimal_phase("A CONTINUACIÓN"))
        self.assertEqual(film.minimal_phase("VUELTA 1 DE 3   /   2 DE 4"), "▶   1/3  ·  2/4")
        with self.assertRaises(ValueError):
            film.minimal_phase("UNKNOWN")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg needed")
    def test_real_composition_synthetic_plates(self):
        cwd = Path.cwd()
        self.addCleanup(os.chdir, cwd)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, out = root/"source", root/"out"
            source.mkdir()
            timing = [[[0,4,"step_touch","CALENTAMIENTO","Paso lateral"],
                       [4,4,None,"DESCANSO","Recupera el aliento"],
                       [8,4,"step_touch","A CONTINUACIÓN","Paso lateral"],
                       [12,4,"step_touch","VUELTA 1 DE 3   /   1 DE 4","Paso lateral"]],
                      [[0,2,"Texto español de ejemplo"]]]
            (source/"timing.json").write_text(json.dumps(timing))
            (source/"voice.srt").write_text("1\n00:00:00,000 --> 00:00:02,000\nTexto español de ejemplo\n")
            sentinel = source/"master.mp4"
            sentinel.write_bytes(b"do not touch")

            def fake_show(im,m,sex,cam,i,x,y,w,h):
                ImageDraw.Draw(im).rectangle((x-40,y-150,x+40,y),fill="teal")
            with patch.object(film,"show",side_effect=fake_show):
                film.compose("full",minimal=True,source_dir=source,output_dir=out)
            self.assertEqual(sentinel.read_bytes(),b"do not touch")
            self.assertEqual((out/"voice.srt").read_bytes(),(source/"voice.srt").read_bytes())
            ass = (out/"layout.ass").read_text()
            for word in ("CALENTAMIENTO","DESCANSO","A CONTINUACIÓN","VUELTA","Texto español"):
                self.assertNotIn(word,ass)
            self.assertIn("▶",ass)
            self.assertIn("Ⅱ  →",ass)
            info = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(out/"master.mp4")]))
            v = info["streams"][0]
            self.assertEqual(len(info["streams"]),1)
            self.assertEqual(int(v["nb_frames"]),384)
            self.assertEqual((v["width"],v["height"]),(1280,720))
            subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(out/"master.mp4"),"-f","null","-"],check=True)
            with self.assertRaises(FileExistsError):
                film.compose("full",minimal=True,source_dir=source,output_dir=out)
            os.chdir(cwd)
