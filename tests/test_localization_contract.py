import unittest
from pydantic import ValidationError
from factory.localization import LocalizationRecipe, source_files


class Contract(unittest.TestCase):
    def recipe(self):
        return {"source_id":"desde-cero-full","voice":"af_heart","plan":{
            "schema_version":1,"status":"DRAFT","job_id":"desde-cero-full",
            "source_locale":"es","locale":"en","duration_seconds":901,
            "model":"qwen3.5:9b","requires_audio_fit_check":True,
            "cues":[{"id":"1","start_ms":0,"end_ms":500,"text":"Hi"}]}}

    def test_allowed(self):
        r = LocalizationRecipe.model_validate(self.recipe())
        self.assertEqual(source_files(r.source_id)["video"].name, "full.mp4")
        self.assertEqual(source_files(r.source_id)["chimes"].name, "timer.wav")

    def test_reject_paths_and_extra(self):
        for key, value in [("source_id","../../etc"),("voice","../voice"),("path","/etc/passwd")]:
            x = self.recipe()
            x[key] = value
            with self.assertRaises(ValidationError):
                LocalizationRecipe.model_validate(x)
