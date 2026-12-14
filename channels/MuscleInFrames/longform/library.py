"""Import an existing Atlantis batch into a self-contained, read-only library."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

FILES = {
    "Cipher.mp3": "d3d0614535a61d748e2fd8d5117fc4d781022a7624794802a2462d8af3fdd522",
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def mapping():
    for name in FILES:
        yield "short/" + name, name
    for move in (
        "row",
        "rowfree",
        "bridge",
        "wall",
        "squat",
        "press",
        "lateral",
        "freepress",
        "freelateral",
    ):
        for sex in ("female", "male"):
            if move in ("row", "press", "lateral") and sex == "female":
                continue
            if move.startswith("free") and sex == "male":
                continue
            root = "fullbody-v3/plates/" + move
            if move in ("squat", "press", "lateral"):
                root = "phase6-muscles/" + move
            if move.startswith("free"):
                root = "hombros/free/" + move[4:]
            for k in range(37):
                suffix = f"/{sex}/{k:02}.png"
                yield root + suffix, "plates/" + move + suffix


def prepare(source, dest):
    dest.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for origin, key in mapping():
        target = dest / key
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / origin, target)
        hashes[key] = digest(target)
        if key in FILES and hashes[key] != FILES[key]:
            raise ValueError(key)
    (dest / "library.json").write_text(json.dumps(hashes, indent=2))


def verify(root):
    manifest = root / "library.json"
    hashes = json.loads(manifest.read_text())
    for _, key in mapping():
        if (
            hashes[key] != FILES.get(key, hashes[key])
            or digest(root / key) != hashes[key]
        ):
            raise ValueError(f"Asset mismatch: {key}")
    return digest(manifest)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    prepare(args.source, args.dest)
    print(verify(args.dest))
