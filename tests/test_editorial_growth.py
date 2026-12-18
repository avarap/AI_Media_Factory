import copy
import json
import unittest
from pathlib import Path

from factory.editorial import validate
from factory.routines import Routine, compile_routine

ROOT = Path(__file__).resolve().parents[1]


class EditorialTests(unittest.TestCase):
    def load(self, name):
        return json.loads((ROOT / "config/editorial" / (name + "_draft.json")).read_text())

    def test_examples_are_draft(self):
        for name in ("fullbody_15min", "short_error_correct"):
            result = validate(self.load(name))
            self.assertTrue(result["brief_pass"])
            self.assertFalse(result["publishable"])
            self.assertIn("visual_review", result["qa_blockers"])

    def test_late_active_and_short_correction_are_rejected(self):
        long = self.load("fullbody_15min")
        long["segments"][0]["kind"] = "intro"
        with self.assertRaisesRegex(ValueError, "active start"):
            validate(long)
        short = self.load("short_error_correct")
        short["segments"][0]["end"] = 5
        short["segments"][1]["start"] = 5
        short["segments"][1]["end"] = 6
        short["segments"][2]["start"] = 6
        with self.assertRaisesRegex(ValueError, "before 5"):
            validate(short)

    def test_invalid_data(self):
        base = self.load("short_error_correct")
        for field, value in (("language", "en"), ("publishable", True), ("state", "READY"),
                             ("thumbnail", "una dos tres cuatro cinco seis"), ("duration", True)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate({**base, field: value})
        for bad in (True, float("nan"), 1):
            brief = copy.deepcopy(base)
            brief["segments"][1]["start"] = bad
            with self.assertRaises(ValueError):
                validate(brief)

    def test_studio_starts_active_preserves_contract(self):
        plan = compile_routine(Routine(title="Piernas", moves=["squat", "bridge"], work=30, rest=10, music=False))
        self.assertEqual(plan["blocks"][0]["scene"], "walk")
        self.assertEqual(plan["speech"][0]["start"], 0)
        self.assertEqual(plan["duration"], 520)
        self.assertEqual(plan["blocks"][-4]["seconds"], 40)
        self.assertEqual(sum(b["seconds"] for b in plan["blocks"]), plan["duration"])
        self.assertEqual(sorted(set(s["start"] for s in plan["speech"])), [s["start"] for s in plan["speech"]])
        self.assertTrue(any("dolor" in s["text"] and s["start"] <= 10 for s in plan["speech"]))
