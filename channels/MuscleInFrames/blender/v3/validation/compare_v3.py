"""Pair the active 4 s V3 screenings with draft plates, without editing either."""
import argparse
import csv
from pathlib import Path
import subprocess as sp

from PIL import Image, ImageDraw, ImageFont

BG, GREEN, LIME = "#faf9f2", "#112f34", "#c8f287"
SEXES = ("female", "male")
HALF = 24
SIZE = (1280, 1400)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def cycle(alternate, isometric=False):
    if isometric:
        return [min(t, HALF, 4 * HALF - t) for t in range(4 * HALF)]
    rep = list(range(HALF + 1)) + list(range(HALF - 1, 0, -1))
    return rep + [i + (48 if alternate else 0) for i in rep]


def backdrop(number, title, index, count):
    page = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(page)
    draw.rectangle((0, 0, 1280, 79), fill=GREEN)
    draw.text((34, 39), f"{number:02}   /   {title}", anchor="lm", fill="white",
              font=ImageFont.truetype(FONT, 32))
    draw.text((1246, 39), f"{index:02}  de  {count:02}", anchor="rm", fill=LIME,
              font=ImageFont.truetype(FONT, 23))
    for y, label, fill in ((80, "ACTUAL", "#e0e8e5"), (720, "PROPUESTA V3", LIME)):
        draw.rectangle((0, y, 1280, y + 51), fill=fill)
        draw.text((640, y + 26), label, anchor="mm", fill=GREEN,
                  font=ImageFont.truetype(FONT, 23))
    draw.line((640, 790, 640, 1330), fill="#d1d9cf", width=2)
    draw.text((34, 1374), "MUSCLE IN FRAMES", anchor="lm", fill=GREEN,
              font=ImageFont.truetype(FONT, 17))
    draw.text((1246, 1374), "REVISIÓN PRIVADA", anchor="rm", fill=GREEN,
              font=ImageFont.truetype(FONT, 17))
    return page


def frames(source, folder, surface):
    indices = cycle((folder / "female/48.png").exists(), folder.name == "iso_curl")
    for sex in SEXES:
        files = {f.name for f in (folder / sex).glob("*.png")}
        if files != {f"{i:02}.png" for i in indices}:
            raise ValueError(f"Incomplete or unsupported cycle: {folder}/{sex}")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "2",
           "-i", str(source), "-vf", "crop=1280:580:0:88", "-pix_fmt", "rgb24",
           "-f", "rawvideo", "-"]
    with sp.Popen(cmd, stdout=sp.PIPE) as decoder:
        for tick, i in enumerate(indices, 1):
            page = surface.copy()
            data = decoder.stdout.read(1280 * 580 * 3)
            page.paste(Image.frombytes("RGB", (1280, 580), data), (0, 132))
            for k, sex in enumerate(SEXES):
                path = folder / sex / f"{i:02}.png"
                with Image.open(path) as plate:
                    box = plate.getchannel("A").getbbox()
                    if (plate.size != (576, 576) or plate.mode != "RGBA" or
                            not box or min(box[:2]) <= 0 or max(box[2:]) >= 576):
                        raise ValueError(f"Check frame boundaries: {path} {box}")
                    page.paste(plate, (32 + 640 * k, 774), plate)
            draw = ImageDraw.Draw(page)
            draw.rounded_rectangle((310, 1370, 970, 1378), radius=4, fill="#dbe0d9")
            draw.rounded_rectangle((310, 1370, 310 + 660 * tick // 96, 1378),
                                   radius=4, fill="#178a79")
            yield page.tobytes()
        if decoder.stdout.read(1) or decoder.wait():
            raise ValueError(f"Expected 96 frames in {source}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("screening", type=Path)
    parser.add_argument("plates", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.catalog.open(encoding="utf-8-sig") as file:
        rows = [(n, row) for n, row in enumerate(csv.DictReader(file), 1)
                if (args.plates / row["id"]).is_dir()]
    if not rows or args.output.exists():
        parser.error("Provide draft plates and an unused output path")
    cmd = ["ffmpeg", "-nostdin", "-n", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", "24",
           "-i", "-", "-c:v", "libx264", "-threads", "4", "-preset", "veryfast",
           "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(args.output)]
    with sp.Popen(cmd, stdin=sp.PIPE) as encoder:
        for index, (number, row) in enumerate(rows, 1):
            source = args.screening / f"{number:02}-{row['id']}.mp4"
            surface = backdrop(number, row["es"], index, len(rows))
            for data in frames(source, args.plates / row["id"], surface):
                encoder.stdin.write(data)
            print(source.name, flush=True)
    if encoder.returncode:
        raise sp.CalledProcessError(encoder.returncode, cmd)


if __name__ == "__main__":
    main()
