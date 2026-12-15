"""Read-only screening clip discovery and persistent human review notes."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from threading import Lock

CLIP_RE = re.compile(r"^(\d{2})-([A-Za-z0-9_]+)\.mp4$")
VALID_STATUSES = ("pending", "approved", "needs_fix")
_LOCK = Lock()


def screening_dir() -> Path:
    return Path(os.environ.get("AMF_SCREENING_DIR", "/screening")).resolve()


def reviews_file() -> Path:
    return Path(
        os.environ.get("AMF_REVIEWS_FILE", "/reviews/motion-reviews.json")
    ).resolve()


def _load_reviews() -> dict:
    path = reviews_file()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_reviews(data: dict) -> None:
    path = reviews_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def list_clips() -> dict:
    root = screening_dir()
    reviews = _load_reviews()
    items = []
    if root.is_dir():
        for entry in sorted(root.iterdir(), key=lambda p: p.name):
            match = CLIP_RE.match(entry.name)
            if not match or not entry.is_file():
                continue
            num, slug = match.groups()
            clip_id = entry.stem
            rev = reviews.get(clip_id, {})
            status = rev.get("status", "pending")
            if status not in VALID_STATUSES:
                status = "pending"
            items.append(
                {
                    "id": clip_id,
                    "number": int(num),
                    "slug": slug,
                    "title": f"{num} · {slug.replace('_', ' ')}",
                    "filename": entry.name,
                    "status": status,
                    "note": str(rev.get("note", "")),
                    "updated_at": rev.get("updated_at"),
                }
            )
    summary = {
        "total": len(items),
        "approved": sum(1 for item in items if item["status"] == "approved"),
        "needs_fix": sum(1 for item in items if item["status"] == "needs_fix"),
        "pending": sum(1 for item in items if item["status"] == "pending"),
    }
    return {"items": items, "summary": summary}


def resolve_video(filename: str) -> Path | None:
    if not CLIP_RE.match(filename):
        return None
    root = screening_dir()
    candidate = (root / filename).resolve()
    if not candidate.is_relative_to(root) or not candidate.is_file():
        return None
    return candidate


def save_review(clip_id: str, status: str, note: str) -> dict | None:
    if status not in VALID_STATUSES:
        raise ValueError("invalid review status")
    root = screening_dir()
    if not CLIP_RE.match(f"{clip_id}.mp4") or not (root / f"{clip_id}.mp4").is_file():
        return None
    clean_note = note.strip()[:500]
    updated_at = datetime.now(timezone.utc).isoformat()
    with _LOCK:
        reviews = _load_reviews()
        reviews[clip_id] = {
            "status": status,
            "note": clean_note,
            "updated_at": updated_at,
        }
        _save_reviews(reviews)
    data = list_clips()
    item = next((i for i in data["items"] if i["id"] == clip_id), None)
    return {"item": item, "summary": data["summary"]}
