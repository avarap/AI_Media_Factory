from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from .plates import plate
from .timeline import FPS, moment

ink, paper, mint, coral = "#102738", "#fff7e6", "#6de9c9", "#ff885d"
tracks = {"ritmo": "curl-f-es", "tempo": "curl-f-en", "control": "curl-m-es", "steady": "curl-m-en"}


@lru_cache(None)
def font(size):
    return ImageFont.truetype("arialbd.ttf", size)


def label(draw, pos, text, size, color, width=840, anchor="lm"):
    while draw.textlength(text, font=font(size)) > width:
        size -= 1
    draw.text(pos, text, font=font(size), fill=color, anchor=anchor)


def frame(i, name, cues, folder, palette="legacy", detail=True):
    tick = moment(i)
    t = i / FPS
    es = name in ("control", "ritmo")
    im = Image.new("RGB", (1080, 1920), ink)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1080, 216), fill=paper)
    topic = {"control": "SIN BALANCEO", "steady": "NO SWING", "ritmo": "RITMO", "tempo": "TEMPO"}[
        name
    ]
    label(d, (76, 86), f"MOTION LAB    /    {topic}", 30, "#007366")
    label(d, (72, 155), "Curl de bíceps" if es else "Biceps curl", 76, ink)
    label(d, (898, 155), f"{tick.remaining:02d} s", 43, ink, anchor="rm")
    im.paste(plate(folder, tick.pose, palette, detail), (0, 216))
    d.line([(66, 465), (198, 465), (333, 634), (485, 634)], fill="white", width=4)
    d.ellipse((477, 626, 493, 642), fill="white", outline="#c04323", width=3)
    label(d, (65, 432), "BÍCEPS" if es else "BICEPS", 33, "white")
    if detail:
        label(d, (803, 573), "AGARRE" if es else "GRIP", 31, "white", anchor="mm")
    action = {
        "lift": ("SUBE", "LIFT"),
        "lower": ("BAJA", "LOWER"),
        "ready": ("PREPÁRATE", "GET READY"),
        "rest": ("DESCANSA", "REST"),
    }[tick.phase][0 if es else 1]
    label(d, (75, 1357), action, 43, mint)
    rep = tick.rep
    label(d, (900, 1357), f"{rep:02d} / 06", 40, mint, anchor="rm")
    for j in range(6):
        x = 75 + j * 140
        d.rounded_rectangle((x, 1400, x + 126, 1412), 6, fill="#426076")
        w = int(126 * max(0, min(1, tick.progress - j)))
        if w:
            d.rectangle((x, 1400, x + w, 1412), fill=mint)
    for start, end, caption in cues:
        if start <= t < end:
            lines = caption.splitlines()
            for j, line in enumerate(lines):
                label(d, (75, 1523 + (j - (len(lines) - 1) / 2) * 68), line, 56, paper, 842)
    timing = "2 s al subir   /   2 s al bajar" if es else "2 s up   /   2 s down"
    label(d, (75, 1656), timing, 33, coral)
    d.line((75, 1720, 903, 1720), fill="#385468", width=2)
    if palette == "legacy":
        label(d, (75, 1768), "Cipher  ·  Kevin MacLeod  ·  CC BY 4.0", 26, "#aac1cc")
    label(
        d,
        (75, 1818),
        "BORRADOR  /  NO PUBLICAR" if es else "DRAFT  /  NOT FOR PUBLICATION",
        23,
        "#aac1cc",
    )
    return im
