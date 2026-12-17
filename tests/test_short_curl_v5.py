"""Tests for the V5 male curl Short recipe and config-driven composer."""
import importlib.util
import json
from pathlib import Path
import py_compile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RECIPE_PATH = ROOT / "channels" / "MuscleInFrames" / "shorts" / "recipes" / "curl_v5_control.json"
COMPOSE_PATH = ROOT / "channels" / "MuscleInFrames" / "shorts" / "compose_short.py"
SCRIPTS = [
    ROOT / "channels" / "MuscleInFrames" / "blender" / "v5" / "build_meshy_rig.py",
    ROOT / "channels" / "MuscleInFrames" / "blender" / "v5" / "render_curl_10s.py",
    ROOT / "channels" / "MuscleInFrames" / "blender" / "v5" / "render_short_curl_20s.py",
    COMPOSE_PATH,
]


class TestShortCurlV5(unittest.TestCase):
    def test_scripts_compile_cleanly(self):
        for script in SCRIPTS:
            self.assertTrue(script.is_file(), f"Missing script: {script}")
            py_compile.compile(str(script), doraise=True)

    def test_recipe_schema_and_virality_constraints(self):
        cfg = json.loads(RECIPE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(cfg["format"], "Short")
        self.assertEqual(cfg["resolution"], [1080, 1920])
        self.assertEqual(cfg["fps"], 24)
        self.assertEqual(cfg["duration"], 20)
        self.assertFalse(cfg["show_intro_logo"])

        # Sections cover [0, duration] continuously without gaps or overlaps
        sections = cfg["sections"]
        self.assertGreaterEqual(len(sections), 4)
        self.assertAlmostEqual(sections[0]["start"], 0.0)
        self.assertAlmostEqual(sections[-1]["end"], float(cfg["duration"]))
        for prev, nxt in zip(sections, sections[1:]):
            self.assertAlmostEqual(prev["end"], nxt["start"])
        for sec in sections:
            self.assertLessEqual(len(sec["headline"].split()), 5)
            self.assertIn(sec["accent"], ("orange", "mint"))

        # Speech cues are strictly increasing and fit within duration
        cues = cfg["speech"]
        self.assertGreaterEqual(len(cues), 4)
        starts = [float(c["start"]) for c in cues]
        self.assertEqual(starts, sorted(starts))
        self.assertEqual(len(starts), len(set(starts)))
        self.assertGreaterEqual(starts[0], 0.0)
        self.assertLess(starts[-1], float(cfg["duration"]) - 1.5)

        # Choreography exposes distinct error (flared elbow) vs good (tucked elbow) angles
        ch = cfg["choreography"]
        self.assertLess(ch["bad_pose"]["arm_tuck_deg"], 0.0)
        self.assertGreater(ch["good_pose"]["arm_tuck_deg"], 8.0)
        self.assertGreater(ch["good_pose"]["bicep_glow_max"], ch["bad_pose"]["bicep_glow_max"])

        # Music attribution and safety note are externalized in the recipe
        self.assertIn("CC BY", cfg["music"]["license"])
        self.assertTrue(cfg["seo"]["description"].strip())
        self.assertTrue(cfg["seo"]["safety_note"].strip())

    def test_composer_helpers_when_media_deps_present(self):
        if importlib.util.find_spec("PIL") is None or importlib.util.find_spec("numpy") is None:
            self.skipTest("Pillow/numpy not installed in host Python (verified in amf-longform container)")
        spec = importlib.util.spec_from_file_location("compose_short", COMPOSE_PATH)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        self.assertEqual(mod.srt_stamp(0.15), "00:00:00,150")
        self.assertEqual(mod.srt_stamp(19.52), "00:00:19,520")
        self.assertEqual(mod.hex_rgba("#ff6a28", 200), (255, 106, 40, 200))
        self.assertAlmostEqual(mod.smoothstep(0.0), 0.0)
        self.assertAlmostEqual(mod.smoothstep(0.5), 0.5)
        self.assertAlmostEqual(mod.smoothstep(1.0), 1.0)


if __name__ == "__main__":
    unittest.main()
