"""Dynamic catalog of approved MuscleInFrames exercises and plate lookup."""

import csv
import json
import os
from pathlib import Path

CORE_MOVES = {
    "squat": ("Sentadilla", "Piernas", "#e6e2fc", "Piernas y glúteos", "Lleva la cadera hacia atrás y mantén los talones apoyados.", True, False),
    "row": ("Remo inclinado", "Espalda", "#dcf2eb", "Espalda y bíceps", "Inclínate desde la cadera y acerca los codos a las costillas.", True, False),
    "wall": ("Flexión de pared", "Pecho", "#ffe8d9", "Pecho y tríceps", "Acerca el pecho a la pared y empuja con control.", False, False),
    "press": ("Press de hombros", "Hombros", "#e0ecff", "Hombros y tríceps", "Empuja hacia arriba sin arquear la espalda.", True, False),
    "lateral": ("Elevación lateral", "Hombros", "#fbefcf", "Hombros", "Eleva los brazos sin superar la altura de los hombros.", True, False),
    "bridge": ("Puente de glúteos", "Glúteos", "#fae3ec", "Glúteos", "Eleva la cadera con control sin apoyar el peso en la cabeza.", False, True),
}

GROUP_META = {
    "pecho": ("Pecho", "#ffe8d9", "Pecho y tríceps"),
    "espalda": ("Espalda", "#dcf2eb", "Espalda y postura"),
    "hombros": ("Hombros", "#e0ecff", "Hombros"),
    "biceps": ("Bíceps", "#efe6ff", "Bíceps"),
    "triceps": ("Tríceps", "#fce8dc", "Tríceps"),
    "piernas": ("Piernas", "#e6e2fc", "Piernas y glúteos"),
    "gluteos": ("Glúteos", "#fae3ec", "Glúteos"),
    "core": ("Core", "#e2f3f5", "Core y estabilidad"),
    "gemelos": ("Gemelos", "#eef2d9", "Gemelos y tobillo"),
    "movilidad": ("Movilidad", "#eaf4ea", "Movilidad y control"),
}

FLOOR_MOVES = {
    "bridge", "floor_press", "squeeze_press", "lying_extension", "close_press",
    "dead_bug", "heel_slide", "pelvic_tilt", "prone_w", "prone_pull",
    "clamshell", "hip_abduction", "external_rotation", "donkey_kick",
    "fire_hydrant", "shoulder_tap", "knee_pushup", "knee_plank", "side_plank",
    "bird_dog", "heel_touch", "floor_crunch", "bridge_march",
}

DEFAULT_CUES = {
    "libre": "Realiza el movimiento de forma controlada y sin dolor.",
    "opcional": "Puedes hacerlo sin peso o con mancuernas ligeras.",
    "mancuernas": "Usa mancuernas ligeras manteniendo el control en todo el recorrido.",
    "mancuerna": "Mantén el tronco estable al trabajar con una mancuerna.",
    "pared": "Apóyate con firmeza y controla la postura en cada repetición.",
    "apoyo": "Usa un apoyo estable para mantener el equilibrio.",
    "apoyo+mancuerna": "Apoya la mano libre y controla el recorrido.",
    "silla": "Usa una silla estable y realiza el gesto sin impulso.",
    "silla+mancuerna": "Mantén el codo estable durante todo el recorrido.",
    "silla+mancuernas": "Usa un asiento estable y deja espacio a ambos lados para bajar las mancuernas.",
}


def _catalog_csv() -> Path:
    return Path(
        os.environ.get(
            "AMF_CATALOG_CSV",
            str(Path(__file__).resolve().parents[1] / "channels/MuscleInFrames/motion_catalog.csv"),
        )
    )


def _final_manifest() -> Path:
    reviews = Path(os.environ.get("AMF_REVIEWS_FILE", "/reviews/motion-reviews.json"))
    return reviews.parent / "final-approved.json"


def _load_csv_rows() -> dict[str, dict]:
    path = _catalog_csv()
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8-sig") as fh:
        return {row["id"]: row for row in csv.DictReader(fh)}


def approved_moves() -> dict[str, dict]:
    """Return approved exercises (always including core 6) keyed by slug."""
    rows = _load_csv_rows()
    approved_ids = set(CORE_MOVES)
    manifest = _final_manifest()
    if manifest.is_file():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for item in data.get("items", []):
                if item.get("slug"):
                    approved_ids.add(item["slug"])
        except (OSError, ValueError, TypeError):
            pass

    result: dict[str, dict] = {}
    ordered_ids = [m for m in rows if m in approved_ids] + [
        m for m in CORE_MOVES if m not in rows
    ]
    for move_id in ordered_ids:
        if move_id in CORE_MOVES:
            name, group, bg, focus, cue, opt, floor = CORE_MOVES[move_id]
            result[move_id] = {
                "id": move_id,
                "name": name,
                "group": group,
                "bg": bg,
                "focus": focus,
                "cue": cue,
                "optional": opt,
                "floor": floor,
            }
            continue
        row = rows.get(move_id)
        if not row:
            continue
        group_name, bg, focus = GROUP_META.get(
            row["grupo"], ("General", "#eef0f6", "Control corporal")
        )
        mat = row.get("material", "libre")
        result[move_id] = {
            "id": move_id,
            "name": row["es"],
            "group": group_name,
            "bg": bg,
            "focus": focus,
            "cue": DEFAULT_CUES.get(mat, DEFAULT_CUES["libre"]),
            "optional": mat in ("opcional", "mancuernas", "mancuerna", "apoyo+mancuerna", "silla+mancuerna", "silla+mancuernas"),
            "floor": move_id in FLOOR_MOVES,
        }
    return result


def find_plate_dir(move: str) -> Path | None:
    """Locate RGBA plate folder (containing female/male PNGs) for a move."""
    previews = Path(os.environ.get("AMF_PREVIEWS_DIR", "/previews"))
    preview_map = {"row": "rowfree", "lateral": "freelateral"}
    p_name = preview_map.get(move, move)
    if (previews / p_name / "female" / "00.png").is_file():
        return previews / p_name

    motion_root = Path(os.environ.get("AMF_MOTION_PLATES_DIR", "/motion_plates"))
    candidates = [
        motion_root / "fixes" / "full" / move,
        motion_root / "batch10" / "full" / move,
        motion_root / "catalog" / "fix2" / "full" / move,
        motion_root / "catalog" / "fix1" / "full" / move,
        motion_root / "catalog" / "full" / move,
        motion_root / "pilot-01" / "full" / move,
    ]
    for candidate in candidates:
        if (candidate / "female" / "00.png").is_file():
            return candidate
    return None
