"""Local Spanish and English Kokoro narration. Run with the isolated audio runtime."""

import json
import sys
import wave

import numpy as np
from kokoro_onnx import Kokoro

from .scripts import scripts


def stamp(seconds):
    s, ms = divmod(round(seconds * 1000), 1000)
    return f"00:00:{s:02},{ms:03}"


def synth(root):
    tts = Kokoro(str(root / "kokoro-v1.0.onnx"), str(root / "voices-v1.0.bin"))
    for name, (voice, cues) in scripts.items():
        if len(sys.argv) > 2 and name not in sys.argv[2:]:
            continue
        lang = "es" if voice.startswith("e") else "en-us"
        rate = 24000
        out = np.zeros(30 * rate)
        timeline, srt = [], []
        for i, (start, limit, caption) in enumerate(cues, 1):
            speed = 0.96
            for attempt in range(4):
                samples, sr = tts.create(
                    caption.replace("\n", " "), voice=voice, speed=speed, lang=lang
                )
                assert sr == rate
                audible = np.flatnonzero(abs(samples) > 0.005)
                samples = samples[max(0, audible[0] - 720) : audible[-1] + 1200]
                duration = len(samples) / rate
                if duration <= limit - start:
                    break
                speed *= duration / (limit - start) * 1.025
            if duration > limit - start:
                raise ValueError(caption)
            samples[:240] *= np.linspace(0, 1, 240)
            samples[-240:] *= np.linspace(1, 0, 240)
            pos = round(start * rate)
            gain = min(0.86 / np.max(abs(samples)), 0.125 / np.sqrt(np.mean(samples**2)))
            out[pos : pos + len(samples)] = samples * gain
            end = min(limit, start + max(1.45, duration + 0.35))
            print(name, i, round(speed, 2), round(duration, 2), flush=True)
            timeline.append([start, end, caption])
            srt.append(f"{i}\n{stamp(start)} --> {stamp(end)}\n{caption}\n")
        (root / f"{name}.srt").write_text("\n".join(srt), encoding="utf-8")
        (root / f"{name}.json").write_text(
            json.dumps(timeline, ensure_ascii=False), encoding="utf-8"
        )
        with wave.open(str(root / f"{name}.wav"), "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", "NONE"))
            wav.writeframes((out * 32767).astype("<i2").tobytes())
