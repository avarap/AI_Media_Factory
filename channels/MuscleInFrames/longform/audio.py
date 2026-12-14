"""Spanish narration and chimes aligned to the workout clock."""

import wave
from pathlib import Path

import numpy as np
import onnxruntime as ort
from kokoro_onnx import Kokoro


def stamp(t):
    m, s = divmod(round(t * 1000), 60000)
    return f"00:{m:02}:{s // 1000:02},{s % 1000:03}"


def synth(recipe, library):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    session = ort.InferenceSession(
        str(library / "kokoro-v1.0.onnx"),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )
    tts = Kokoro.from_session(session, str(library / "voices-v1.0.bin"))
    rate = 24000
    audio = np.zeros(rate * recipe.get("duration", 900), dtype="float32")
    captions = []
    srt = []
    cues = recipe["speech"]
    for i, cue in enumerate(cues, 1):
        t, line = cue["start"], cue["text"]
        limit = cues[i]["start"] if i < len(cues) else recipe.get("duration", 900)
        samples, sr = tts.create(line, voice="ef_dora", lang="es", speed=1.01)
        end = t + len(samples) / rate
        if (
            sr != rate
            or end > limit
            or not np.isfinite(samples).all()
            or np.max(abs(samples)) < 0.005
        ):
            raise ValueError(f"Invalid audio for cue {i}, end={end}, limit={limit}")
        audio[t * rate : t * rate + len(samples)] = samples
        captions.append((t, end, line))
        srt.append(f"{i}\n{stamp(t)} --> {stamp(end)}\n{line}\n\n")
        if i % 10 == 0:
            print("Voice", i, "/", len(cues))
    Path("voice.srt").write_text("".join(srt), encoding="utf8")
    for name in ["voice", "chimes"]:
        if name == "chimes":
            audio.fill(0)
            x = np.arange(3600) / rate
            t = 0
            for b in recipe["blocks"]:
                if 330 <= t <= recipe.get("duration", 900) - 90:
                    for j in [3, 2, 1, 0]:
                        audio[(t - j) * rate : (t - j) * rate + 3600] = (
                            0.09
                            * np.sin(2 * np.pi * (880 if not j else 600) * x)
                            * np.sin(np.pi * x / 0.15) ** 2
                        )
                t += b["seconds"]
        with wave.open(name + ".wav", "wb") as w:
            w.setparams((1, 2, rate, 0, "NONE", ""))
            w.writeframes((np.clip(audio, -1, 1) * 32000).astype("<i2").tobytes())
    return captions
