"""Only reduced previews of exercises, never original assets or model files."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, Response
from PIL import Image

VIEWS = {
    "squat": ("squat", "female", 28),
    "row": ("row", "male", 33),
    "wall": ("wall", "female", 30),
    "press": ("press", "male", 24),
    "lateral": ("freelateral", "female", 36),
    "bridge": ("bridge", "male", 34),
}


@lru_cache(maxsize=12)
def frames(move, animated):
    folder, sex, k = VIEWS[move]
    sequence = list(range(0, 37, 2)) + list(range(34, 0, -2)) if animated else [k]
    images = []
    for n in sequence:
        with Image.open(Path("/previews") / folder / sex / f"{n:02}.png") as source:
            images.append(
                source.convert("RGBA").resize((384, 384), Image.Resampling.LANCZOS)
            )
    buf = BytesIO()
    images[0].save(
        buf,
        "WEBP",
        save_all=True,
        append_images=images[1:],
        duration=100,
        loop=0,
        quality=88,
    )
    return buf.getvalue()


def gallery(move: str, animated: bool = False):
    if move not in VIEWS:
        raise HTTPException(404)
    return Response(
        frames(move, animated),
        media_type="image/webp",
        headers={"Cache-Control": "private, max-age=3600"},
    )
