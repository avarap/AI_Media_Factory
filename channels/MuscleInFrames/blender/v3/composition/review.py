"""Silent A/B motion reviews. Use only checked transparent renders."""

import subprocess
from functools import lru_cache

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

TITLES = {
    "squat": ("Sentadilla sin peso", "Sin material"),
    "lateral": ("Elevaciones laterales", "Dos mancuernas"),
    "press": ("Press de hombros", "Dos mancuernas"),
}
SEXES = ("female", "male")
FOCUS = {
    "squat": "Cuádriceps y glúteos",
    "lateral": "Deltoides lateral",
    "press": "Deltoides anterior",
}
DARK = "#112939"
MINT = "#69e1bd"
FF = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-v", "error", "-y"]
FPS = 24
HALF = 36
CYCLE = HALF * 2
REPS = 3


def phase(i):
    step = i % CYCLE
    return min(step, CYCLE - step)


@lru_cache(None)
def font(size):
    return ImageFont.truetype("arialbd.ttf", size)


def background(move, sex):
    gradient = Image.linear_gradient("L").resize((768, 768))
    top = "#d1e4df" if sex == "female" else "#d2dfe9"
    plate = ImageOps.colorize(gradient, top, "#fff8e9")
    mask = Image.new("L", plate.size)
    pen = ImageDraw.Draw(mask)
    floor = {"squat": 722, "lateral": 719, "press": 735}[move]
    pen.ellipse((239, floor - 22, 533, floor + 11), 60)
    plate.paste(DARK, (0, 0, 768, 768), mask.filter(ImageFilter.GaussianBlur(14)))
    contact = Image.new("L", plate.size)
    centers = (
        [(361, 722, 48), (406, 711, 41)]
        if move == "squat"
        else [(334, floor, 27), (432, floor - 2, 27)]
    )
    for x, y, r in centers:
        ImageDraw.Draw(contact).ellipse((x - r, y - 6, x + r, y + 3), 130)
    plate.paste(DARK, (0, 0, 768, 768), contact.filter(ImageFilter.GaussianBlur(4)))
    return plate


def panels(folder, move, sex):
    bg = background(move, sex)
    frames = []
    feet = []
    for k in range(HALF + 1):
        with Image.open(folder / move / sex / f"{k:02}.png") as im:
            if im.mode != "RGBA" or im.size != (768, 768):
                raise ValueError(f"Bad plate dimensions {move}/{sex}/{k}")
            bounds = im.getbbox()
            if not bounds or min(*bounds[:2], 768 - bounds[2], 768 - bounds[3]) < 10:
                raise ValueError(f"Clipped or empty pose {move}/{sex}/{k}")
            feet.append(bounds[3])
            layer = bg.copy()
            layer.paste(im, mask=im.getchannel("A"))
            frames.append(layer)
    if max(feet) - min(feet) > 1:
        raise ValueError("Check foot contact")
    return frames


def pair(move, left, right, i, highlighted=True):
    image = Image.new("RGB", (1536, 1024), DARK)
    image.paste(left, (0, 144))
    image.paste(right, (768, 144))
    d = ImageDraw.Draw(image)
    idx = list(TITLES).index(move) + 1
    title, gear = TITLES[move]
    d.text((56, 31), f"MOTION LAB     /     V3     /     0{idx}", MINT, font(22), anchor="lt")
    d.text((52, 70), title, "white", font(52), anchor="lt")
    if highlighted:
        d.text((1470, 53), FOCUS[move], "#ff997b", font(39), anchor="rm")
    else:
        d.text((1470, 65), gear, "#f8e4ce", font(32), anchor="rm")
    d.text((1470, 107), "PREVISUALIZACIÓN   ·   SIN PUBLICAR", "#bed0d6", font(19), anchor="rm")
    d.line((767, 144, 767, 911), fill="#b5c8c8", width=2)
    for x, label in [(36, "V3   /   F"), (804, "V3   /   M")]:
        d.text((x, 179), label, DARK, font(22), anchor="lm")
    down = (i % CYCLE < HALF) == (move == "squat")
    d.text((54, 966), "BAJADA" if down else "SUBIDA", MINT, font(30), anchor="lm")
    d.text((1470, 966), f"{1 + i // CYCLE} / {REPS}", "white", font(32), anchor="rm")
    for j in range(REPS):
        x = 261 + j * 354
        w = round(334 * max(0, min(1, (i + 1) / CYCLE - j)))
        d.rectangle((x, 961, x + 334, 971), fill="#355467")
        if w:
            d.rectangle((x, 961, x + w, 971), fill=MINT)
    return image


def encode(path, size, make):
    cmd = FF + [
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        size,
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for i in range(CYCLE * REPS):
            p.stdin.write(make(i).tobytes())
    if p.returncode:
        raise RuntimeError(path)


def assemble(folder, highlighted=True):
    folder = folder.resolve()
    out = folder / "review"
    out.mkdir(exist_ok=True)
    strip = Image.new("RGB", (768, 1536))
    for j, move in enumerate(TITLES):
        left, right = [panels(folder, move, s) for s in SEXES]
        for sex, seq in zip(SEXES, [left, right]):
            encode(out / f"{move}-{sex}.mp4", "768x768", lambda i, seq=seq: seq[phase(i)])

        def view(i, move=move, left=left, right=right):
            return pair(move, left[phase(i)], right[phase(i)], i, highlighted)

        encode(out / f"{move}.mp4", "1536x1024", view)
        strip.paste(view(HALF - 1).resize((768, 512)), (0, 512 * j))
        print("Encoded", move, flush=True)
    strip.save(out / "poses.png")
    (out / "order.txt").write_text("".join(f"file '{m}.mp4'\n" for m in TITLES), encoding="ascii")
    subprocess.run(
        FF
        + [
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            "order.txt",
            "-c:v",
            "copy",
            "-movflags",
            "+faststart",
            "phase6.mp4",
        ],
        cwd=out,
        check=True,
    )
