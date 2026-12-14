import json
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from v3.audio.mix import CIPHER as credit
from v3.audio.mix import mix
from v3.composition.overlay import frame, tracks

ff = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-y"]


def build(root, name):
    folder = root / "male" if name in ("control", "steady") else root.parent / "v3"
    tag = tracks[name]
    cues = json.loads((root / f"{name}.json").read_text(encoding="utf-8"))
    (root / f"{tag}.srt").write_bytes((root / f"{name}.srt").read_bytes())
    frame(106, name, cues, folder).save(root / f"{tag}.png")
    # Keep the music behind narration. Different excerpts for the two lessons.
    offset = 32 if name in ("ritmo", "tempo") else 64
    mix(root / f"{name}.wav", root / f"{tag}-mix.wav", root / "Cipher.mp3", offset)
    if "--preview" in sys.argv:
        return
    cmd = ff + [
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1080x1920",
        "-r",
        "24",
        "-i",
        "-",
        "-i",
        str(root / f"{tag}-mix.wav"),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "16",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-metadata",
        "comment=" + credit,
        "-metadata:s:a:0",
        "language=" + ("spa" if tag.endswith("es") else "eng"),
        str(root / f"{tag}.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(720):
            proc.stdin.write(frame(i, name, cues, folder).tobytes())
    if proc.returncode:
        raise RuntimeError(tag)
    print(tag, flush=True)


if __name__ == "__main__":
    for name in tracks:
        build(Path(sys.argv[1]), name)
