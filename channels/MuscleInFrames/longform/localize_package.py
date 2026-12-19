"""Generate a DRAFT English audio package, without touching the source assets."""
import argparse
import json
import math
import re
import subprocess
from pathlib import Path

from .localize_voice import render
from .localize_qa import audit, levels, probe, reference_timeline, sha

STAMP = re.compile(r"(\d\d):(\d\d):(\d\d),(\d{3})")
TIMING = re.compile(r"(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})")


def milliseconds(value):
    h, m, s, ms = map(int, STAMP.fullmatch(value).groups())
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def source_cues(path):
    blocks = re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").strip())
    result = []
    for block in blocks:
        lines = block.splitlines()
        match = TIMING.fullmatch(lines[1].strip()) if len(lines) >= 3 else None
        if not match or not lines[0].strip().isdigit():
            raise ValueError("Invalid source SRT")
        result.append((lines[0].strip(), *map(milliseconds, match.groups())))
    return result


def fit_plan(plan, source):
    """Expand allowed speech window only into verified silence; never shift starts."""
    if (plan.get("schema_version"), plan.get("status"), plan.get("locale")) != (1, "DRAFT", "en"):
        raise ValueError("Expected English draft")
    cues = plan["cues"]
    if not 1 <= len(cues) <= 180 or [
        (c["id"], c["start_ms"], c["end_ms"]) for c in cues
    ] != source_cues(source):
        raise ValueError("Plan does not match source SRT timing")
    duration_ms = round(plan["duration_seconds"] * 1000)
    fitted = []
    for i, c in enumerate(cues):
        next_start = cues[i+1]["start_ms"] if i+1 < len(cues) else duration_ms
        if not 0 <= c["start_ms"] < c["end_ms"] <= next_start:
            raise ValueError("Invalid cue timing")
        end = max(c["end_ms"], min(c["end_ms"] + 1200, next_start - 250))
        fitted.append({**c, "end_ms": end})
    return {**plan, "cues": fitted}


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
                    "-n", *map(str, args)], check=True, timeout=180)


def package(plan, library, voice, video, source_srt, music, chimes, out, tts_factory=None):
    """All destinations must be fresh. No upload or approval is performed."""
    requested_duration = plan["duration_seconds"]
    if not isinstance(requested_duration, (int, float)) or not math.isfinite(requested_duration) or not 1 <= requested_duration <= 1800:
        raise ValueError("Invalid duration")
    # The actual video stream owns the timeline. Accept only the observed class
    # of small positive padding or sub-frame rounding, not a different video.
    video_duration, video_start = reference_timeline(video)
    delta = requested_duration - video_duration
    if not 1 <= video_duration <= 1800 or not -.1 < delta <= 1.1 or abs(video_start) >= .1:
        raise ValueError("Plan duration inconsistent with reference video")
    duration = math.floor(video_duration * 1000 + 1e-6) / 1000
    for p in (music, chimes):
        stem_duration = probe(p)
        if not math.isfinite(stem_duration) or abs(stem_duration - duration) > 1.1:
            raise ValueError(f"Duration inconsistent with source: {p.name}")
    # Revalidate every original cue against the shorter timeline BEFORE TTS.
    # A speech overrun raises in render(); do not truncate existing narration.
    fitted = fit_plan({**plan, "duration_seconds": duration}, source_srt)
    out.mkdir(parents=True, exist_ok=False)
    stem = out / "voice.en.wav"
    render(fitted, library, stem, voice, tts_factory=tts_factory)
    premix = out / "premix.wav"
    final = out / "audio.en.m4a"
    ffmpeg("-i", stem, "-i", music, "-i", chimes, "-filter_complex",
           "[0:a]highpass=f=85,acompressor=threshold=0.075:ratio=3:attack=6:release=100:makeup=2.8[v];"
           "[1:a]volume=0.36[m];[v][m][2:a]amix=inputs=3:duration=first:normalize=0,"
           "alimiter=limit=0.83:latency=1:level=0[a]",
           "-map", "[a]", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", premix)
    loud, _ = levels(premix)
    if not -70 < loud < 0:
        raise ValueError("Invalid premix loudness")
    ffmpeg("-i", premix, "-af",
           f"volume={-15.7-loud}dB,alimiter=limit=0.78:attack=5:release=100:latency=1:level=0",
           "-c:a", "aac", "-b:a", "192k", final)
    checked = audit(video, final)
    if not checked["technical_pass"]:
        raise ValueError("Final audio QA failed: " + ", ".join(checked["technical_failures"]))
    (out / "voice.en.fit.json").write_text(json.dumps(fitted, ensure_ascii=False, indent=2))
    manifest = {
        "state": "DRAFT", "publishable": False, "language": "en", "voice": voice,
        "duration_seconds": checked["audio_seconds"],
        "requested_duration_seconds": requested_duration,
        "reference_duration_seconds": video_duration,
        "duration_adjustment_seconds": round(duration - requested_duration, 6),
        "lufs": checked["lufs"], "true_peak": checked["true_peak_dbtp"],
        "file_sha256": checked["file_sha256"],
        "sources": {"video": checked["video_sha256"],
                    **{name: sha(p) for name, p in
                       (("srt", source_srt), ("music", music), ("chimes", chimes))}},
        "qa_blockers": checked["qa_blockers"],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "library", "video", "source-srt", "music", "chimes", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--voice", required=True)
    args = parser.parse_args()
    package(json.loads(args.plan.read_text()), args.library, args.voice,
            args.video, args.source_srt, args.music, args.chimes, args.out)


if __name__ == "__main__":
    main()
