import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from channels.MuscleInFrames.longform import assembly, audio
from channels.MuscleInFrames.scripts import retention_script


CHANNEL_DIR = Path(__file__).resolve().parents[1] / "channels" / "MuscleInFrames"


class RetentionScriptTests(unittest.TestCase):
    def test_master_exercises_csv_valid_and_complete(self):
        exercises = retention_script.load_exercises(
            CHANNEL_DIR / "catalog" / "exercises.csv"
        )
        for expected in (
            "sentarse_levantarse",
            "talones_de_pie",
            "sentadilla_asistida",
            "talones_sentado",
            "squat",
            "row",
            "wall",
            "press",
        ):
            self.assertIn(expected, exercises)
            self.assertTrue(exercises[expected]["nombre"])
            self.assertTrue(exercises[expected]["preparacion"])
            self.assertTrue(exercises[expected]["clave_tecnica"])

        with TemporaryDirectory() as tmp:
            bad_csv = Path(tmp) / "bad.csv"
            bad_csv.write_text("id,nombre\nsquat,Sentadilla\n", encoding="utf8")
            with self.assertRaises(ValueError):
                retention_script.load_exercises(bad_csv)

    def test_channel_voice_timestamps_monotonic_and_bounded(self):
        voice_data = json.loads(
            (CHANNEL_DIR / "brand" / "channel_voice.json").read_text(encoding="utf8")
        )
        cues = voice_data["cues"]
        retention_script.validate_cues(cues, max_end_sec=901.0)
        starts = {c["id"]: c["start_sec"] for c in cues}
        self.assertEqual(starts["calentamiento_cuenta_atras"], 112.0)
        self.assertEqual(starts["micro_recompensa_min6"], 350.0)

        for bad_cues in (
            [{"id": "a", "start_sec": 10.0, "end_sec": 10.0, "rate": 1.0, "text": "x"}],
            [
                {"id": "a", "start_sec": 0.0, "end_sec": 5.0, "rate": 1.0, "text": "x"},
                {"id": "b", "start_sec": 4.5, "end_sec": 8.0, "rate": 1.0, "text": "y"},
            ],
            [{"id": "a", "start_sec": 899.0, "end_sec": 902.0, "rate": 1.0, "text": "x"}],
        ):
            with self.assertRaises(ValueError):
                retention_script.validate_cues(bad_cues, max_end_sec=901.0)

    def test_hybrid_audio_resolution_priority(self):
        with TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            ch = tmp_root / "MuscleInFrames"
            shutil.copytree(CHANNEL_DIR / "catalog", ch / "catalog")
            shutil.copytree(CHANNEL_DIR / "brand", ch / "brand")
            shutil.copytree(CHANNEL_DIR / "routines", ch / "routines")

            # Master clip exists in brand/audio_clips/
            master_hook = ch / "brand" / "audio_clips" / "hook_intro.wav"
            master_hook.write_bytes(b"RIFF_MASTER")
            master_rest = ch / "brand" / "audio_clips" / "descanso_24s.wav"
            master_rest.write_bytes(b"RIFF_REST")

            # Routine override exists for hook_intro.wav (should beat brand/audio_clips)
            overrides = tmp_root / "overrides"
            overrides.mkdir()
            override_hook = overrides / "hook_intro.wav"
            override_hook.write_bytes(b"RIFF_OVERRIDE")

            out_dir = tmp_root / "out"
            artifacts = retention_script.generate_artifacts(
                channel_dir=ch,
                routine_path=ch / "routines" / "piernas_silla_v1.json",
                out_dir=out_dir,
                voice_overrides_dir=overrides,
            )

            payload = json.loads(artifacts["voice_cues"].read_text(encoding="utf8"))
            by_id = {c["id"]: c for c in payload["cues"]}

            # 1. Override wins
            self.assertEqual(by_id["hook_intro"]["audio_source"], "voicestudio")
            self.assertEqual(
                Path(by_id["hook_intro"]["resolved_audio_path"]),
                override_hook.resolve(),
            )

            # 2. Brand clip wins when no override
            self.assertEqual(by_id["vuelta1_d1_rest"]["audio_source"], "voicestudio")
            self.assertEqual(
                Path(by_id["vuelta1_d1_rest"]["resolved_audio_path"]),
                master_rest.resolve(),
            )

            # 3. Fallback to TTS when no .wav exists on disk
            self.assertEqual(by_id["hook_material"]["audio_source"], "tts")
            self.assertEqual(
                Path(by_id["hook_material"]["resolved_audio_path"]),
                (out_dir / "tts_clips" / "hook_material.wav").resolve(),
            )

    def test_srt_and_seo_generation(self):
        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "out"
            artifacts = retention_script.generate_artifacts(
                channel_dir=CHANNEL_DIR,
                routine_path=CHANNEL_DIR / "routines" / "piernas_silla_v1.json",
                out_dir=out_dir,
            )

            srt = artifacts["subtitles"].read_text(encoding="utf8")
            self.assertIn("00:00:00,500 --> 00:00:07,500", srt)
            self.assertIn("sentarse y levantarse", srt)
            self.assertIn("elevación de talones sentado", srt)

            meta = artifacts["youtube_metadata"].read_text(encoding="utf8")
            self.assertIn("TITLE: Piernas fuertes en casa en 15 min | Con silla y sin saltos", meta)
            self.assertIn(
                "02:00 Vuelta 1: Sentarse y levantarse, Elevación de talones de pie, "
                "Sentadilla asistida y Elevación de talones sentado",
                meta,
            )
            self.assertIn("https://www.youtube.com/playlist?list=PL_MUSCLEINFRAMES_PIERNAS", meta)
            self.assertIn("https://www.youtube.com/watch?v=NEXT_PIERNAS_V1", meta)

    def test_hybrid_tts_skips_voicestudio_and_builds_ffmpeg_filter(self):
        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            vs_wav = tmp_dir / "vs_clip.wav"
            vs_wav.write_bytes(b"RIFF_VS")
            tts_wav = tmp_dir / "tts_clips" / "c2.wav"

            cues = [
                {
                    "id": "c1",
                    "start_sec": 0.5,
                    "end_sec": 3.5,
                    "rate": 1.0,
                    "text": "Frase de estudio",
                    "audio_source": "voicestudio",
                    "resolved_audio_path": str(vs_wav),
                },
                {
                    "id": "c2",
                    "start_sec": 8.0,
                    "end_sec": 12.0,
                    "rate": 1.02,
                    "text": "Frase dinámica",
                    "audio_source": "tts",
                    "resolved_audio_path": str(tts_wav),
                },
            ]

            called_with = []

            class FakeTTS:
                def create(self, text, voice, lang, speed):
                    called_with.append((text, voice, lang, speed))
                    return np.ones(2400, dtype="float32") * 0.2, 24000

            audio.synth_hybrid({"cues": cues}, tmp_dir, tts_factory=lambda _lib: FakeTTS())
            self.assertEqual(len(called_with), 1)
            self.assertEqual(called_with[0][0], "Frase dinámica")
            self.assertTrue(tts_wav.is_file())

            flt = assembly.build_hybrid_audio_filter(
                cues=cues,
                cue_input_start=0,
                music_input_idx=2,
                duration=901.0,
            )
            self.assertIn("loudnorm=I=-16", flt)
            self.assertIn("adelay=500|500", flt)
            self.assertIn("adelay=8000|8000", flt)
            self.assertIn("sidechaincompress", flt)
            self.assertIn("amix=inputs=2", flt)


if __name__ == "__main__":
    unittest.main()
