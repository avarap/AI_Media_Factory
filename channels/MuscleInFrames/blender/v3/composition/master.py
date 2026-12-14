"""Build the silent picture once. Soundtrack-specific credits live with the export."""

import json
import subprocess

import imageio_ffmpeg

from ..validation.media import manifest
from .overlay import frame
from .timeline import FPS, FRAMES


def picture(plates, script, captions, target, palette, detail=True):
    cues = json.loads(captions.read_text(encoding="utf-8")) if captions else []
    previous = 0
    for start, end, text in cues:
        if not previous <= start < end <= FRAMES / FPS or not text.strip():
            raise ValueError("Invalid or overlapping subtitles")
        previous = end
    sources = {"captions": captions} if captions else {}
    for layer in ["body", "hand"] if detail else ["body"]:
        for k in range(49):
            p = plates / f"{layer}{k:02}.png"
            if not p.is_file():
                raise FileNotFoundError(p)
            sources[p.stem] = p
    if target.exists() or target.with_suffix(".json").exists():
        raise FileExistsError("Choose a new picture name")
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1080x1920",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "16",
        "-movflags",
        "+faststart",
        str(target),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(FRAMES):
            proc.stdin.write(frame(i, script, cues, plates, palette, detail).tobytes())
    if proc.returncode:
        raise RuntimeError("Picture encoding failed")
    manifest(
        target, sources, script=script, background=palette, detail=detail, frames=FRAMES, fps=FPS
    )
