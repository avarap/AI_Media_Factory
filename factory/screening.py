"""Read-only screening clip discovery and persistent human review notes."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from threading import Lock

CLIP_RE = re.compile(r"^(\d{2})-([A-Za-z0-9_]+)\.mp4$")
VALID_STATUSES = ("pending", "approved", "needs_fix")
STANDARD_TAGS = (
    "esterilla",
    "alternar",
    "manos",
    "colision",
    "recorrido",
    "codos",
    "estatico",
    "guia_visual",
)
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
                    "has_left": resolve_video(entry.name, "L") is not None,
                    "status": status,
                    "tags": [t for t in rev.get("tags", []) if t in STANDARD_TAGS],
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
    final_info = {"count": 0, "promoted_at": None, "up_to_date": False}
    manifest_path = reviews_file().parent / "final-approved.json"
    approved_sig = [
        (item["id"], item["updated_at"])
        for item in items
        if item["status"] == "approved"
    ]
    if manifest_path.is_file():
        try:
            final_data = json.loads(manifest_path.read_text(encoding="utf-8"))
            final_sig = [
                (entry.get("id"), entry.get("updated_at"))
                for entry in final_data.get("items", [])
            ]
            final_info = {
                "count": int(final_data.get("count", 0)),
                "promoted_at": final_data.get("promoted_at"),
                "up_to_date": bool(approved_sig) and final_sig == approved_sig,
            }
        except (OSError, ValueError, TypeError):
            pass
    return {"items": items, "summary": summary, "final": final_info}


def resolve_video(filename: str, side: str = "R") -> Path | None:
    if not CLIP_RE.fullmatch(filename) or side not in ("L", "R"):
        return None
    root = screening_dir()
    folder = root / "left" if side == "L" else root
    candidate = (folder / filename).resolve()
    if candidate.parent != folder or not candidate.is_file():
        return None
    return candidate


def save_review(clip_id: str, status: str, note: str, tags: list[str] | None = None) -> dict | None:
    if status not in VALID_STATUSES:
        raise ValueError("invalid review status")
    root = screening_dir()
    if not CLIP_RE.match(f"{clip_id}.mp4") or not (root / f"{clip_id}.mp4").is_file():
        return None
    clean_note = note.strip()[:500]
    clean_tags = [t for t in (tags or []) if t in STANDARD_TAGS]
    updated_at = datetime.now(timezone.utc).isoformat()
    with _LOCK:
        reviews = _load_reviews()
        prev_status = reviews.get(clip_id, {}).get("status")
        reviews[clip_id] = {
            "status": status,
            "tags": clean_tags,
            "note": clean_note,
            "updated_at": updated_at,
        }
        _save_reviews(reviews)
    final_data = None
    if status == "approved" or prev_status == "approved":
        final_data = promote_approved()
    data = list_clips()
    item = next((i for i in data["items"] if i["id"] == clip_id), None)
    return {"item": item, "summary": data["summary"], "final": final_data or data["final"]}


def promote_approved() -> dict:
    """Copy approved screening clips and write final-approved.json manifest."""
    root = screening_dir()
    final_dir = reviews_file().parent / "final"
    manifest_path = reviews_file().parent / "final-approved.json"
    with _LOCK:
        data = list_clips()
        approved = [item for item in data["items"] if item["status"] == "approved"]
        final_dir.mkdir(parents=True, exist_ok=True)
        keep_files = {item["filename"] for item in approved}
        for existing in final_dir.glob("*.mp4"):
            if existing.name not in keep_files:
                existing.unlink()
        left_dir = final_dir / "left"
        keep_left = {item["filename"] for item in approved if item["has_left"]}
        for existing in left_dir.glob("*.mp4"):
            if CLIP_RE.fullmatch(existing.name) and existing.name not in keep_left:
                existing.unlink()
        entries = []
        promoted_at = datetime.now(timezone.utc).isoformat()
        for item in approved:
            src = root / item["filename"]
            if not src.is_file():
                continue
            dst = final_dir / item["filename"]
            digest = _copy_verified(src, dst)
            extra = {}
            if item["has_left"]:
                left_dir.mkdir(exist_ok=True)
                extra["left_sha256"] = _copy_verified(root / "left" / src.name, left_dir / src.name)
                extra["left_filename"] = "left/" + src.name
            entries.append(
                {
                    **extra,
                    "id": item["id"],
                    "number": item["number"],
                    "slug": item["slug"],
                    "filename": item["filename"],
                    "sha256": digest,
                    "note": item["note"],
                    "updated_at": item["updated_at"],
                }
            )
        payload = {
            "promoted_at": promoted_at,
            "count": len(entries),
            "items": entries,
        }
        tmp = manifest_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, manifest_path)
    return payload


def _copy_verified(src: Path, dst: Path) -> str:
    def sha256(path):
        with path.open("rb") as fh:
            return hashlib.file_digest(fh, "sha256").hexdigest()

    digest = sha256(src)
    if not dst.is_file() or sha256(dst) != digest:
        tmp = dst.with_suffix(".tmp")
        shutil.copy2(src, tmp)
        if sha256(tmp) != digest:
            raise OSError("Screening copy mismatch")
        os.replace(tmp, dst)
    return digest
