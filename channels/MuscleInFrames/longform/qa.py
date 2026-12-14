import json
import subprocess as sp
from pathlib import Path

from .library import digest


def validate(recipe):
    duration = recipe.get("duration", 900)
    blocks = recipe["blocks"]
    if sum(b["seconds"] for b in blocks) != duration or any(
        b["seconds"] <= 0 or b["seconds"] % 2 for b in blocks
    ):
        raise ValueError("Invalid duration in positive two-second units")
    if not recipe["speech"]:
        raise ValueError("Empty narration")
    last = -1
    for cue in recipe["speech"]:
        if (
            type(cue["start"]) is not int
            or not last < cue["start"] < duration
            or not cue["text"].strip()
        ):
            raise ValueError("Invalid speech cue")
        last = cue["start"]


def check(duration=900):
    file = Path("workout.mp4")
    info = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", file]
        )
    )
    video, audio = info["streams"]
    if (
        video["codec_name"],
        video["width"],
        video["height"],
        video["pix_fmt"],
        video["avg_frame_rate"],
        video["nb_frames"],
    ) != ("h264", 1280, 720, "yuv420p", "24/1", str(duration * 24)):
        raise ValueError(video)
    if (
        audio["codec_name"] != "aac"
        or audio["sample_rate"] != "48000"
        or audio["channels"] != 2
        or any(abs(float(s["duration"]) - duration) > 0.04 for s in [video, audio])
    ):
        raise ValueError(audio)
    sp.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", file, "-f", "null", "-"], check=True
    )

    def video_hash(p):
        return (
            sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    p,
                    "-map",
                    "0:v",
                    "-c",
                    "copy",
                    "-f",
                    "hash",
                    "-",
                ]
            )
            .decode()
            .strip()
        )

    stream = video_hash(file)
    if video_hash("master.mp4") != stream:
        raise ValueError("Video changed during mix")
    return {
        "frames": duration * 24,
        "duration": duration,
        "video_hash": stream,
        "file_sha256": digest(file),
        "voice_sha256": digest(Path("voice.wav")),
    }
