import functools
import math
import os
from pathlib import Path
import subprocess as sp

from PIL import Image, ImageDraw, ImageFont

F = "ffmpeg"
dark = "#11282e"
teal = "#09665d"
lime = "#c8fa79"
paper = "#f7f5eb"


@functools.lru_cache(None)
def font(n):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf", n
    )


spec = {
    "introShoulders": [
        ("freepress", "01   PRESS DE HOMBROS"),
        ("lateral", "02   ELEVACIÓN LATERAL"),
    ],
    "freepress": [("freepress", "SIN PESO")],
    "freelateral": [("freelateral", "SIN PESO")],
    "lateral": [("freelateral", "SIN PESO"), ("lateral", "MANCUERNAS")],
    "intro1": [("squat", "01   SENTADILLA"), ("row", "02   REMO")],
    "intro2": [("wall", "03   FLEXIÓN DE PARED"), ("press", "04   PRESS DE HOMBROS")],
    "intro3": [("bridge", "05   PUENTE DE GLÚTEOS"), ("equipment", "MATERIAL")],
    "row": [("rowfree", "SIN PESO"), ("row", "MANCUERNAS")],
    "press": [("freepress", "SIN PESO"), ("press", "MANCUERNAS")],
    "squat": [("squat", "SIN PESO")] * 2,
    "wall": [("wall", "PESO CORPORAL")] * 2,
    "bridge": [("bridge", "PESO CORPORAL")] * 2,
    "practice": [("rowfree", "SIN PESO")] * 2,
}


def _resolve_plate_dir(library, move):
    local = library / "plates" / move
    if (local / "female" / "00.png").is_file():
        return local
    motion_root = Path(os.environ.get("AMF_MOTION_PLATES_DIR", "/motion_plates"))
    for sub in ("fixes/full", "batch10/full", "catalog/fix2/full", "catalog/fix1/full", "catalog/full", "pilot-01/full"):
        candidate = motion_root / sub / move
        if (candidate / "female" / "00.png").is_file():
            return candidate
    return local


@functools.lru_cache(80)
def plate(library, move, k, i):
    sex = ["female", "male"][i]
    size = 610 if move == "bridge" else 490
    folder = _resolve_plate_dir(library, move)
    with Image.open(folder / sex / f"{k:02}.png") as img:
        return img.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)


def draw(mode, k, library, title, recipe):
    def text(x, y, s, size=24, color=dark, anchor="lm"):
        d.text((x, y), s, font=font(size), fill=color, anchor=anchor)

    def box(x, y, w, h, c, r=18):
        d.rounded_rectangle((x, y, x + w, y + h), r, fill=c)

    im = Image.new("RGBA", (1280, 720), paper)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1280, 87), fill=dark)
    text(38, 44, "MUSCLE", 28, lime)
    text(164, 44, "IN FRAMES", 28, "white")
    d.rectangle((0, 615, 1280, 720), fill=dark)
    if mode in ("freepress", "freelateral"):
        im.alpha_composite(plate(library, mode, k, 0), (635, 92))
        box(65, 195, 170, 42, teal)
        text(150, 216, "SIN PESO", 20, "white", "mm")
        words = (
            ["Press de", "hombros"] if mode == "freepress" else ["Elevación", "lateral"]
        )
        for j, word in enumerate(words):
            text(62, 305 + j * 70, word, 68)
        text(67, 468, "Movimiento lento y cómodo", 26, teal)
    elif mode in spec or (_resolve_plate_dir(library, mode) / "female" / "00.png").is_file():
        d.line((640, 125, 640, 585), fill="#d4d8cc", width=2)
        pairs = spec[mode] if mode in spec else [(mode, "EJERCICIO"), (mode, "CONTROL")]
        for i, (m, label) in enumerate(pairs):
            x = [322, 958][i]
            if m == "equipment":
                text(735, 210, "Prepara tu espacio", 39)
                for j, s in enumerate(
                    ["Pared despejada", "Esterilla", "Mancuernas opcionales"]
                ):
                    box(735, 284 + j * 68, 18, 18, teal, 8)
                    text(775, 293 + j * 68, s, 29)
            else:
                plate_img = plate(library, m, k, i)
                if m != "bridge":
                    a = x - 55 if m == "wall" else x
                    d.ellipse((a - 92, 545, a + 92, 562), fill="#d1d9cf")
                im.alpha_composite(
                    plate_img, (x - plate_img.width // 2, 8 if m == "bridge" else 92)
                )
            if recipe.get("hud") == "minimal":
                continue
            box(x - 159, 569, 318, 38, teal)
            text(x, 588, label, 19, "white", "mm")
    else:
        label, title, hint, icon = {
            "walk": (
                "01   /   ACTIVACIÓN",
                "Marcha en el sitio",
                "Pasos suaves y brazos relajados",
                "steps",
            ),
            "roll": (
                "02   /   MOVILIDAD",
                "Círculos de hombros",
                "Pequeños y sin forzar",
                "circle",
            ),
            "again": (
                "03   /   ACTIVACIÓN",
                "Vuelve a caminar",
                "Suelta los brazos",
                "steps",
            ),
            "ready": (
                "ANTES DE EMPEZAR",
                "Prepárate",
                "Respira y prepara el espacio",
                "rest",
            ),
            "cool": (
                "RECUPERACIÓN",
                "Camina despacio",
                "Reduce el ritmo poco a poco",
                "steps",
            )
            if title == "Hombros"
            else (
                "RECUPERACIÓN",
                "Respira despacio",
                "Reduce el ritmo poco a poco",
                "circle",
            ),
            "finish": (
                title.upper(),
                "Sesión completada",
                "Gracias por entrenar conmigo",
                "end",
            ),
            "rest": ("RECUPERACIÓN", "Descanso", "Respira a tu ritmo", "rest"),
        }[mode]
        text(70, 220, label, 24, teal)
        text(65, 310, title, 63)
        text(70, 390, hint, 29, teal)
        x = 1000
        y = 330
        d.ellipse((x - 155, y - 155, x + 155, y + 155), fill="#e1ead9")
        if icon == "steps":
            for i in [0, 1]:
                a = x - 42 + i * 84
                b = y + int((1 - 2 * i) * 34 * math.sin(math.pi * k / 24))
                box(a - 26, b - 63, 52, 84, teal, 25)
                box(a - 22, b + 29, 44, 33, teal, 15)
        elif icon == "rest":
            for a in [x - 46, x + 14]:
                box(a, y - 54, 32, 108, teal, 10)
        elif icon == "circle":
            d.ellipse((910, 240, 1090, 420), outline=teal, width=5)
            a = math.pi * k / 24
            u = x + 90 * math.cos(a)
            v = y + 90 * math.sin(a)
            d.ellipse((u - 17, v - 17, u + 17, v + 17), fill=teal)
        else:
            d.line([(923, 330), (980, 385), (1078, 265)], fill=teal, width=21)
            if not recipe.get("music", True):
                return im.convert("RGB")
            text(70, 470, "Música   ·   Cipher — Kevin MacLeod (incompetech.com)", 21)
            text(70, 506, "CC BY 4.0   ·   creativecommons.org/licenses/by/4.0/", 20)
            text(
                70,
                541,
                "Edición, mezcla, repetición y fundidos   ·   Voz sintética",
                18,
                teal,
            )
    return im.convert("RGB")


def _max_frame(library, m):
    folder = _resolve_plate_dir(library, m) / "female"
    if (folder / "72.png").is_file() and not (folder / "36.png").is_file():
        return 72  # Two separate half-repetitions, 00–24 and 48–72.
    if (folder / "36.png").is_file():
        return 36
    if (folder / "24.png").is_file():
        return 24
    return 36


def _cycle_frame(move, t, max_k):
    if max_k == 72:
        offset, tick = divmod(t % 96, 48)
        return 48 * offset + min(tick, 48 - tick)
    # One second up, two seconds at full tension, one second down at 24 fps.
    if move == "iso_curl":
        return round(min(t, 24, 96 - t) * (max_k / 24))
    return round(min(t, 96 - t) * (max_k / 48))


def render(plan, library, title, recipe):
    for m in dict.fromkeys(b["scene"] for b in plan):
        is_move = m in spec or (_resolve_plate_dir(library, m) / "female" / "00.png").is_file()
        n = 96 if is_move else 48
        max_k = _max_frame(library, m) if is_move else 47
        p = sp.Popen(
            [
                F,
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-s",
                "1280x720",
                "-pix_fmt",
                "rgb24",
                "-r",
                "24",
                "-i",
                "-",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "15",
                "-pix_fmt",
                "yuv420p",
                "-bf",
                "0",
                m + ".mp4",
            ],
            stdin=sp.PIPE,
        )
        for t in range(n):
            pic = draw(
                m,
                _cycle_frame(m, t, max_k) if is_move else t,
                library,
                title,
                recipe,
            )
            p.stdin.write(pic.tobytes())

        p.stdin.close()
        if p.wait():
            raise RuntimeError(m)
