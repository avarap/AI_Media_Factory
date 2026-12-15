"""Pinned review metadata. Only the viewer's browser loads the selected GIF."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from factory import catalog

BASE = Path("/motion_plates/comparison/v1")
REV = "7455efae41b330c265e7cd4b78dfa848e7ce5ebd"
SOURCE = "https://github.com/avarap/exercises-dataset/blob/" + REV + "/"
GIF_ROOT = "https://raw.githubusercontent.com/avarap/exercises-dataset/" + REV + "/videos/"
CHECKSUM = "656634224b8977b99a6d765470ee123260d4979715eaa4e7c0b7c8bb0d79f93d"


def links():
    names = catalog._load_csv_rows()
    result = {}
    for line in Path(__file__).with_suffix(".psv").read_text(encoding="utf-8").splitlines():
        slug, code, check = line.split("|")
        if slug in result or not check or not re.fullmatch(r"(?:~?\d{4})?", code):
            raise ValueError("Invalid reference mapping")
        result[slug] = {
            "title": names[slug]["es"], "check": check, "id": code.lstrip("~"),
            "kind": "variant" if code.startswith("~") else "match" if code else "none",
        }
    if result.keys() != names.keys():
        raise ValueError("Catalog changed")
    return result


@lru_cache(maxsize=1)
def _load():
    if (BASE / "revision").read_text().strip() != REV:
        raise ValueError("Review updated source before using")
    raw = (BASE / "exercises.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != CHECKSUM:
        raise ValueError("Invalid dataset checksum")
    items = {}
    for row in json.loads(raw):
        key = row["id"]
        path = row["gif_url"]
        if not re.fullmatch(r"\d{4}", key) or key in items or not re.fullmatch(
            rf"videos/{key}-[\w-]+\.gif", path, re.ASCII
        ):
            raise ValueError("Unexpected exercise identifier")
        items[key] = {
            "id": key, "name": row["name"], "equipment": row["equipment"],
            "target": row["target"], "secondary": row["secondary_muscles"],
            "steps": {lang: row["instruction_steps"][lang] for lang in ("es", "en")},
            "url": SOURCE + path,
            "gif": GIF_ROOT + path.removeprefix("videos/"),
        }
    mapping = links()
    if len(items) != 1324 or any(m["id"] and m["id"] not in items for m in mapping.values()):
        raise ValueError("Missing references")
    return items, {
        "mapping": mapping, "options": [[k, v["name"]] for k, v in items.items()],
        "license": (BASE / "LICENSE").read_text(encoding="utf-8"),
        "notice": (BASE / "NOTICE.md").read_text(encoding="utf-8"),
        "source": SOURCE + "README.md",
    }


def index():
    return _load()[1]


def detail(number):
    return _load()[0].get(number)
