import hashlib
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def ff(*args, capture=False):
    return subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-hide_banner",
            "-v",
            "error",
            "-nostdin",
            *map(str, args),
        ],
        check=True,
        capture_output=capture,
    )


def video_hash(path):
    return (
        ff(
            "-i",
            path,
            "-map",
            "0:v:0",
            "-c:v",
            "copy",
            "-f",
            "hash",
            "-hash",
            "sha256",
            "-",
            capture=True,
        )
        .stdout.decode()
        .strip()
    )


def manifest(target, inputs, **info):
    record = dict(
        status="DRAFT",
        file=target.name,
        sha256=digest(target),
        inputs={k: {"name": v.name, "sha256": digest(v)} for k, v in inputs.items()},
        **info,
    )
    target.with_suffix(".json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
