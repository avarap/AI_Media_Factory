"""Read-only technical QA for an existing localized AAC track against its video."""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path


def probe(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)], text=True, timeout=30))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def levels(path):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
                        "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, check=True, timeout=180)
    s = p.stderr.rsplit("Summary:", 1)[-1]
    return float(s.split("I:")[1].split()[0]), float(s.split("Peak:")[1].split()[0])


def streams(path):
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)],
        text=True, timeout=30))["streams"]


def duration(stream, path):
    value = float(stream.get("duration", "nan"))
    start = float(stream.get("start_time", 0))
    if not math.isfinite(value) or value <= 0 or not math.isfinite(start):
        raise ValueError(f"Unknown stream duration/start: {path.name}")
    return value, start


def reference_timeline(video):
    video = Path(video)
    vs = [s for s in streams(video) if s["codec_type"] == "video"
          and not s.get("disposition", {}).get("attached_pic")]
    if len(vs) != 1:
        raise ValueError("Expected one reference video stream")
    return duration(vs[0], video)


def audit(video, audio):
    """Measure without modifying either file. Human review always remains required."""
    video, audio = Path(video), Path(audio)
    vd, vst = reference_timeline(video)
    aa = streams(audio)
    if len(aa) != 1 or aa[0]["codec_type"] != "audio":
        raise ValueError("Expected one standalone audio stream")
    a = aa[0]
    ad, ast = duration(a, audio)
    loud, peak = levels(audio)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(audio),
                    "-map", "0:a:0", "-f", "null", "-"], check=True, timeout=180)
    failures = []
    if abs(ad - vd) >= .1 or abs(ast - vst) >= .1:
        failures.append("timeline_mismatch")
    if (a["codec_name"], a.get("sample_rate"), a.get("channels")) != ("aac", "48000", 2):
        failures.append("audio_format")
    if not -18 < loud < -13:
        failures.append("loudness")
    if not math.isfinite(peak) or peak > -1:
        failures.append("true_peak")
    return {
        "state": "DRAFT", "publishable": False, "technical_pass": not failures,
        "video_seconds": vd, "audio_seconds": ad, "delta_seconds": round(ad - vd, 6),
        "video_start_seconds": vst, "audio_start_seconds": ast,
        "codec": a["codec_name"], "sample_rate": int(a["sample_rate"]),
        "channels": a["channels"], "lufs": loud if math.isfinite(loud) else None,
        "true_peak_dbtp": peak if math.isfinite(peak) else None,
        "file_sha256": sha(audio), "video_sha256": sha(video),
        "technical_failures": failures,
        "qa_blockers": [*failures, "human_review", "rights_review", "stem_alignment_review"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.video, args.audio)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["technical_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
