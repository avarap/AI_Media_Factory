"""Encode independent V3 review takes. Run with only the output folder writable."""
import argparse
import csv
import json
from pathlib import Path
import subprocess as sp

from PIL import Image, ImageDraw

from compare_v3 import cycle
from review60 import BG, GREEN, GROUPS, LIME, SEXES, fingerprint, font

SIDES = {
    "hip_abduction": ("Pierna derecha", "Pierna izquierda"),
    "side_plank": ("Antebrazo derecho", "Antebrazo izquierdo"),
    "suitcase_march": ("Mano derecha", "Mano izquierda"),
    "single_calf": ("Apoyo derecho", "Apoyo izquierdo"),
}


def encode(root, target, number, row, label, revision, total):
    isometric = row["id"] == "iso_curl"
    indices = cycle((root / "female/48.png").exists(), isometric)
    for sex in SEXES:
        folder = root / sex
        if {p.name for p in folder.glob("*.png")} != {f"{i:02}.png" for i in indices}:
            raise ValueError(f"Incomplete take in {folder}")
    page = Image.new("RGB", (1280, 720), BG)
    draw = ImageDraw.Draw(page)
    draw.rectangle((0, 0, 1280, 83), fill=GREEN)
    draw.text((30, 41), f"{number:02} / {total}", font=font(22), fill=LIME, anchor="lm")
    size = 32
    while font(size).getlength(row["es"]) > 780:
        size -= 1
    draw.text((152, 41), row["es"], font=font(size), fill="white", anchor="lm")
    draw.text((1245, 41), label, font=font(22), fill=LIME, anchor="rm")
    draw.line((640, 110, 640, 650), fill="#d1d9cf", width=2)
    draw.text((32, 690), "MUSCLE IN FRAMES", font=font(16), fill=GREEN, anchor="lm")
    draw.text((1248, 690), f"V3    /    REV. {revision}", font=font(16), fill=GREEN, anchor="rm")
    target.parent.mkdir(exist_ok=True, parents=True)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "1280x720", "-r", "24", "-i", "-", "-c:v", "libx264", "-threads", "3",
           "-pix_fmt", "yuv420p", "-crf", "17", "-movflags", "+faststart", str(target)]
    with sp.Popen(cmd, stdin=sp.PIPE) as encoder:
        for tick, frame in enumerate(indices, 1):
            view = page.copy()
            for col, sex in enumerate(SEXES):
                path = root / sex / f"{frame:02}.png"
                with Image.open(path) as plate:
                    box = plate.getchannel("A").getbbox()
                    if (plate.size != (576, 576) or plate.mode != "RGBA" or
                            not box or min(box[:2]) <= 0 or max(box[2:]) >= 576):
                        raise ValueError(f"Check frame boundaries: {path} {box}")
                    view.paste(plate, (32 + col*640, 88), plate)
            bar = ImageDraw.Draw(view)
            if isometric:
                phase = "SUBE" if tick <= 24 else "MANTÉN" if tick <= 72 else "BAJA"
                bar.rounded_rectangle((562, 333, 718, 389), 14, GREEN)
                bar.text((640, 361), phase, font=font(22), fill=LIME, anchor="mm")
            bar.rounded_rectangle((310, 687, 970, 694), 3, "#dbe0d9")
            bar.rounded_rectangle((310, 687, 310 + 660*tick//len(indices), 694), 3, "#178a79")
            encoder.stdin.write(view.tobytes())
    if encoder.returncode:
        raise sp.CalledProcessError(encoder.returncode, cmd)
    stream = json.loads(sp.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", str(target)
    ]))["streams"][0]
    if [stream[k] for k in ("codec_name", "width", "height", "r_frame_rate", "nb_frames", "duration")] != [
            "h264", 1280, 720, "24/1", "96", "4.000000"]:
        raise ValueError(f"Unexpected video parameters: {target}")
    sp.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(target), "-f", "null", "-"], check=True)
    print(target, label, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("plates", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--revision", type=int, default=6)
    args = parser.parse_args()
    checks = []
    with args.catalog.open(encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
        for number, row in enumerate(rows, 1):
            move = row["id"]
            root = args.plates / move
            if not root.is_dir():
                continue
            labels = SIDES.get(move, (GROUPS[row["grupo"]],))
            for take, label in enumerate(labels):
                side = "left" if take else ""
                target = args.output / side / f"{number:02}-{move}.mp4"
                encode(root / side, target, number, row, label, args.revision, len(rows))
                checks.append(f"{fingerprint(target)}  {target.relative_to(args.output)}\n")
    if not checks:
        parser.error("No clips to encode")
    (args.output / "SHA256SUMS").write_text("".join(checks), encoding="ascii")


if __name__ == "__main__":
    main()
