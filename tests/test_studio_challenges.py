import unittest
from factory.short_jobs import ShortSelection, snapshot
from factory.routines import Routine, compile_routine


class Challenges(unittest.TestCase):
    def test_variants(self):
        for move in ('squat', 'wall'):
            for reps in (2, 3, 4):
                for hud in ('checks', 'counter'):
                    for narration in (True, False):
                        selection = ShortSelection(template_id='challenge-v3', exercise=move,
                                                   reps=reps, hud=hud, narration=narration)
                        recipe = snapshot(selection)
                        cfg = recipe['config']
                        self.assertEqual(cfg['duration'], reps*4+2)
                        self.assertEqual(cfg['hud'], hud)
                        self.assertEqual(bool(cfg['voice']), narration)
                        self.assertEqual(len(cfg['speech']), reps+1 if narration else 0)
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
