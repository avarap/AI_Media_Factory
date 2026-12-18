"""Offline English narration stem from a translated draft voice plan.

Run from repository root with python -m channels.MuscleInFrames.longform.localize_voice.
No upload, publication, music mix, or video render.
"""
import argparse
import json
import math
import wave
from pathlib import Path

import numpy as np

from .audio import _default_kokoro

RATE = 24000


def render(plan, library, output, voice, tts_factory=None):
    if (plan.get("schema_version"), plan.get("status"), plan.get("locale")) != (1, "DRAFT", "en"):
        raise ValueError("Expected English draft voice plan v1")
    duration = plan["duration_seconds"]
    if not isinstance(duration, (float, int)) or not math.isfinite(duration) or not 0 < duration <= 7200:
        raise ValueError("Invalid duration")
    cues = plan["cues"]
    if not isinstance(cues, list) or not 1 <= len(cues) <= 180:
        raise ValueError("Invalid cues")
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    last = 0
    ids = set()
    for c in cues:
        start, end = c["start_ms"], c["end_ms"]
        if (type(start) is not int or type(end) is not int or
                not last <= start < end <= round(duration * 1000) or
                not isinstance(c["id"], str) or c["id"] in ids or
                not isinstance(c["text"], str) or not c["text"].strip() or len(c["text"]) > 750):
            raise ValueError("Invalid cue")
        last = end
        ids.add(c["id"])
    if not isinstance(voice, str) or not voice.startswith(("af_", "am_", "bf_", "bm_")):
        raise ValueError("Choose an installed English Kokoro voice")
    lang = "en-us" if voice[0] == "a" else "en-gb"
    tts = (tts_factory or _default_kokoro)(Path(library))
    segments = []
    for c in cues:
        start, end = round(c["start_ms"] * RATE / 1000), round(c["end_ms"] * RATE / 1000)
        samples, sr = tts.create(c["text"], voice=voice, lang=lang, speed=1.0)
        samples = np.asarray(samples)
        if sr != RATE or samples.ndim != 1 or not samples.size or not np.isfinite(samples).all() or np.max(np.abs(samples)) < .005:
            raise ValueError(f"Invalid narration for cue {c['id']}")
        if len(samples) > end - start:
            raise ValueError(f"Cue {c['id']} exceeds slot: shorten translation and retry")
        segments.append((start, (np.clip(samples, -1, 1) * 32000).astype("<i2").tobytes()))
    total = round(duration * RATE)

    def silence(w, frames):
        while frames > 0:
            n = min(frames, RATE)
            w.writeframesraw(b"\0" * (2 * n))
            frames -= n

    # All cue durations validated before any audio file is written; never overwrite.
    with output.open("xb") as f, wave.open(f, "wb") as w:
        w.setparams((1, 2, RATE, total, "NONE", ""))
        pos = 0
        for start, pcm in segments:
            silence(w, start - pos)
            w.writeframesraw(pcm)
            pos = start + len(pcm) // 2
        silence(w, total - pos)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--voice", required=True, help="Installed, approved English Kokoro voice")
    args = parser.parse_args()
    render(json.loads(args.plan.read_text(encoding="utf-8")), args.library, args.out, args.voice)


if __name__ == "__main__":
    main()
