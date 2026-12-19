import unittest
from unittest.mock import patch
from factory.short_jobs import ShortSelection, snapshot
from factory.routines import Routine, compile_routine


class Challenges(unittest.TestCase):
    @patch("factory.short_jobs.coach_available", return_value=False)
    def test_without_clip(self, available):
        cfg = snapshot(ShortSelection(template_id="challenge-v3"))["config"]
        self.assertEqual((cfg["voice"], cfg["duration"]), ("ef_dora", 14))

    @patch("factory.short_jobs.coach_available", return_value=True)
    def test_variants(self, available):
        for move in ('squat', 'wall'):
            for reps in (2, 3, 4):
                for hud in ('checks', 'counter'):
                    for narration in (True, False):
                        selection = ShortSelection(template_id='challenge-v3', exercise=move,
                                                   reps=reps, hud=hud, narration=narration)
                        recipe = snapshot(selection)
                        cfg = recipe['config']
                        coach = move == 'wall' and reps == 3
                        self.assertEqual(cfg['duration'], 12 if coach else reps*4+2)
                        if coach and narration:
                            self.assertEqual(cfg['voice'], 'coach-wall-3-es')
                            cues = cfg['coach']['captions']
                            self.assertEqual(len(cues), 8)
                            for n, cue in enumerate(cues[2::2], 1):
                                self.assertLessEqual(cue[0], n*cfg['step_frames']/24)
                                self.assertGreater(cue[1], n*cfg['step_frames']/24)
                        self.assertEqual(cfg['hud'], hud)
                        self.assertEqual(bool(cfg['voice']), narration)
                        self.assertEqual(len(cfg['speech']), reps+1 if narration and not coach else 0)
                        self.assertEqual(snapshot(ShortSelection(**recipe['selection'])), recipe)

    def test_invalid(self):
        for bad in [dict(exercise='../'), dict(reps=True), dict(reps=5), dict(hud='other'),
                    dict(narration='false'), dict(template_id='wall-cta-v1', reps=2)]:
            with self.assertRaises(ValueError):
                ShortSelection(**{'template_id':'challenge-v3', **bad})

    def test_hud(self):
        routine = Routine(title='Reto', moves=['wall','bridge'], hud='minimal')
        self.assertEqual(compile_routine(routine)['hud'], 'minimal')
        self.assertEqual(compile_routine(routine)['duration'], 540)
        with self.assertRaises(ValueError):
            Routine(title='Reto', moves=['wall'], hud='unsafe')
