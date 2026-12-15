"""Assemble review clips in an isolated folder. Requires Pillow and FFmpeg."""
import hashlib
import json
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

MOVES = [
    ("curl", "Curl de bíceps", "Bíceps"),
    ("hammer", "Curl martillo", "Bíceps y antebrazos"),
    ("kickback", "Extensión posterior", "Tríceps"),
    ("front_raise", "Elevación frontal", "Deltoides anterior"),
    ("floor_press", "Press de pecho en el suelo", "Pectorales"),
    ("rdl", "Peso muerto rumano", "Isquiotibiales y glúteos"),
    ("reverse_lunge", "Zancada hacia atrás", "Cuádriceps y glúteos"),
    ("calf_raise", "Elevación de talones", "Gemelos"),
    ("bird_dog", "Bird dog", "Zona media y glúteos"),
    ("march", "Marcha en el sitio", "Parte anterior del muslo"),
]
ALT = {"reverse_lunge", "bird_dog", "march"}
OUT = Path("review")
SEX = ("female", "male")
INK = "#102f33"
PAPER = "#f8f7f0"
LIME = "#c4f189"


def font(size, bold=True):
    suffix = "-Bold" if bold else ""
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{suffix}.ttf", size)


def sequence(move):
    half = 13 if move == "march" else 36
    first = list(range(half + 1)) + list(range(half - 1, 0, -1))
    if move in ALT:
        first += [2 * half + i if i else 0 for i in first]
    return first * (3 if move == "march" else 1 if move in ALT else 2)


def board(number, title, focus):
    page = Image.new("RGB", (1280, 720), PAPER)
    d = ImageDraw.Draw(page)
    d.rectangle((0, 0, 1280, 82), fill=INK)
    d.text((32, 40), f"{number:02} / 10", font=font(23), fill=LIME, anchor="lm")
    d.text((162, 40), title, font=font(33), fill="white", anchor="lm")
    d.ellipse((860, 35, 874, 49), fill="#ff613b")
    d.text((888, 41), focus, font=font(22), fill="white", anchor="lm")
    d.line((640, 110, 640, 652), fill="#dadcd5", width=2)
    d.text((32, 690), "MUSCLE IN FRAMES", font=font(16), fill=INK, anchor="lm")
    d.text((1248, 690), "V3    /    REVISIÓN", font=font(16), fill=INK, anchor="rm")
    return page


def verify(path, count):
    info = subprocess.check_output([
        "ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
        "-show_streams", "-of", "json", str(path)
    ])
    stream = json.loads(info)["streams"][0]
    assert int(stream["nb_read_frames"]) == count
    assert stream["codec_name"] == "h264" and stream["pix_fmt"] == "yuv420p"
    assert stream["r_frame_rate"] == "24/1"
    assert (stream["width"], stream["height"]) == (1280, 720)


def clip(number, move, title, focus, overview, hashes):
    order = sequence(move)
    paths = [Path("full", move, sex) for sex in SEX]
    deadline = time.monotonic() + 1200
    while not all((p / f"{max(order):02}.png").exists() for p in paths):
        if time.monotonic() > deadline:
            raise TimeoutError(move)
        time.sleep(3)
    time.sleep(1)
    for p in paths:
        assert (p / "motion.blend").stat().st_size
        assert {int(f.stem) for f in p.glob("*.png")} == set(order)
    page = board(number, title, focus)
    frames = {}
    for i in sorted(set(order)):
        canvas = page.copy()
        for k, p in enumerate(paths):
            path = p / f"{i:02}.png"
            hashes.append(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + str(path))
            im = Image.open(path)
            assert im.mode == "RGBA" and im.size == (768, 768)
            box = im.getchannel("A").getbbox()
            assert box and min(box[:2]) > 0 and max(box[2:]) < 768, path
            tile = im.resize((590, 590), Image.Resampling.LANCZOS)
            canvas.paste(tile, (25 + k * 640, 85), tile)
            if i == (13 if move == "march" else 36):
                x = (number - 1) % 2 * 540
                y = (number - 1) // 2 * 289
                if k == 0:
                    pen = ImageDraw.Draw(overview)
                    pen.rectangle((x, y, x + 539, y + 38), fill=INK)
                    pen.text((x+14, y+7), f"{number:02}   {title}", font=font(19), fill="white")
                tile = im.resize((248, 248), Image.Resampling.LANCZOS)
                overview.paste(tile, (x + 10 + k*270, y + 40), tile)
        frames[i] = canvas
    assert frames[0].tobytes() != frames[order[len(order)//4]].tobytes() or move == "march"
    target = OUT / f"{number:02}-{move}.mp4"
    proc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", "1280x720", "-r", "24", "-i", "-", "-c:v", "libx264",
        "-threads", "3", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags",
        "+faststart", str(target)
    ], stdin=subprocess.PIPE)
    for n, i in enumerate(order):
        frame = frames[i].copy()
        draw = ImageDraw.Draw(frame)
        draw.rounded_rectangle((310, 687, 970, 694), radius=3, fill="#dbe0d9")
        draw.rounded_rectangle((310, 687, 310+660*(n+1)/len(order), 694), radius=3, fill="#178a79")
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    assert proc.wait() == 0
    verify(target, len(order))
    print(target, len(order), flush=True)
    return target, len(order)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=False)
    overview = Image.new("RGB", (1080, 1445), PAPER)
    hashes = []
    results = [clip(i, *spec, overview, hashes) for i, spec in enumerate(MOVES, 1)]
    overview.save(OUT / "poses.jpg", quality=94)
    (OUT / "plates.sha256").write_text("\n".join(hashes) + "\n")
    (OUT / "list.txt").write_text("".join(f"file '{p.name}'\n" for p, _ in results))
    combined = OUT / "V3-lote-10.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-f", "concat", "-i", str(OUT / "list.txt"),
                    "-c", "copy", "-movflags", "+faststart", str(combined)], check=True)
    verify(combined, sum(n for _, n in results))
