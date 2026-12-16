"""Only reduced previews of exercises, never original assets or model files."""

from functools import lru_cache
from io import BytesIO

from fastapi import HTTPException, Response
from PIL import Image

from factory.catalog import approved_moves, find_plate_dir


@lru_cache(maxsize=128)
def frames(move, animated):
    plate_dir = find_plate_dir(move)
    if plate_dir is None:
        raise HTTPException(404)
    female_dir = plate_dir / "female"
    available = sorted(
        int(p.stem) for p in female_dir.glob("*.png") if p.stem.isdigit()
    )
    if not available:
        raise HTTPException(404)
    max_frame = min(36, available[-1])
    if animated and 72 in available and 36 not in available:
        sequence = [
            offset + round(min(t, 20 - t) * 2.4)
            for offset in (0, 48) for t in range(20)
        ]
    elif animated and move == "iso_curl" and max_frame == 24:
        # Match the 4 s review loop at the gallery's 10 fps.
        sequence = [round(min(t, 10, 40 - t) * 2.4) for t in range(40)]
    elif animated:
        seq = [i for i in range(0, max_frame + 1, 2) if (female_dir / f"{i:02}.png").is_file()]
        sequence = seq + list(reversed(seq[1:-1]))
    else:
        mid = available[min(len(available) - 1, int(len(available) * 0.75))]
        sequence = [mid]
    images = []
    for n in sequence:
        with Image.open(female_dir / f"{n:02}.png") as source:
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
    if move not in approved_moves():
        raise HTTPException(404)
    return Response(
        frames(move, animated),
        media_type="image/webp",
        headers={"Cache-Control": "private, max-age=3600"},
    )
