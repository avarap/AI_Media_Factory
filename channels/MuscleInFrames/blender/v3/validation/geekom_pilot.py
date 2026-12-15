"""Build the V3 CPU pilot review from isolated plates on GEEKOM."""
from pathlib import Path
import csv
import hashlib
import subprocess
from collections import Counter

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

root = Path("/pilot")
live = Path("/plates")
sexes = ("female", "male")
moves = {"squat": "Sentadilla", "lateral": "Elevaciones laterales", "press": "Press de hombros"}
with (root / "motion_catalog.csv").open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({r["id"] for r in rows}) == 60
assert {p.name for p in live.iterdir() if p.is_dir()} == {
    name for r in rows for name in r["placas_activas"].split("|") if name
}
print(Counter(r["grupo"] for r in rows))
files = [f"{i:02}.png" for i in range(37)]
for folder in live.glob("*/*"):
    if folder.is_dir():
        assert sorted(p.name for p in folder.glob("*.png")) == files
        for filename in files:
            with Image.open(folder / filename) as im:
                im.load()
                assert im.mode == "RGBA" and im.size == (768, 768)
print("Live verified", len(list(live.glob("*/*/*.png"))), flush=True)

def font(size):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)

def canvas(title):
    sheet = Image.new("RGB", (1280, 720), "#f6f5ee")
    pen = ImageDraw.Draw(sheet)
    pen.rectangle((0, 0, 1280, 79), fill="#102c31")
    pen.text((34, 24), "MUSCLE IN FRAMES", font=font(23), fill="#c1ec82")
    pen.text((1240, 19), title, font=font(30), fill="white", anchor="ra")
    pen.line((640, 105, 640, 690), fill="#d0d5cc", width=2)
    return sheet

def place(sheet, im, x, y, size):
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    sheet.paste(im, (x, y), im)

contact = Image.new("RGB", (960, 540), "#f6f5ee")
for j, move in enumerate(moves):
    for k, sex in enumerate(sexes):
        for i, t in enumerate((0, 18, 36)):
            im = Image.open(root / "out" / move / sex / files[t])
            place(contact, im, 320*j + 160*k, 180*i, 160)
contact.save(root / "poses.jpg", quality=94)
if not (root / "full/press/male/36.png").exists():
    raise SystemExit("Full render pending")

hashes = []
for move, title in moves.items():
    frames = []
    for sex in sexes:
        folder = root / "full" / move / sex
        assert sorted(p.name for p in folder.glob("*.png")) == files
        assert (folder / "motion.blend").stat().st_size > 0
        delta = []
        for filename in files:
            path = folder / filename
            im = Image.open(path)
            assert im.mode == "RGBA" and im.size == (768, 768)
            box = im.getchannel("A").getbbox()
            assert box and min(box[:2]) > 0 and max(box[2:]) < 768, path
            hashes.append(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + str(path.relative_to(root)))
            ref = live / move / sex / filename
            if ref.exists():
                diff = ImageChops.difference(Image.open(ref).getchannel("A"), im.getchannel("A"))
                delta.append(ImageStat.Stat(diff).mean[0])
        print(move, sex, "mean alpha difference / 255", sum(delta)/len(delta) if delta else "no reference", flush=True)
    for i, filename in enumerate(files):
        frame = canvas(title)
        for k, sex in enumerate(sexes):
            place(frame, Image.open(root / "full" / move / sex / filename), 640*k, 80, 640)
        frames.append(frame.tobytes())
    if move == "squat":
        pipe = subprocess.Popen(["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                 "-s", "1280x720", "-r", "24", "-i", "-", "-c:v", "libx264",
                                 "-threads", "3", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags",
                                 "+faststart", str(root / "pilot.mp4")], stdin=subprocess.PIPE)
    for _ in range(2):
        for frame in frames + frames[-2:0:-1]:
            pipe.stdin.write(frame)
pipe.stdin.close()
assert pipe.wait() == 0
(root / "SHA256SUMS").write_text("\n".join(hashes) + "\n")
