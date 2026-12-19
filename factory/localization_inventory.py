"""Read-only inventory of existing videos and possible source audio stems.

Only exact video hashes establish a byte-identical source; matching SRTs are
review hints, not permission to localize or publish.
"""
import argparse
import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

LANG = re.compile(r"\.(en|de|fr|pt|it)\.(srt|m4a|wav|json|jpg|png)$", re.I)


def files(root):
    """Do not follow symlinks, and fail loudly on unreadable directories."""
    def fail(error):
        raise error
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=fail):
        dirs[:] = sorted(d for d in dirs if not (Path(directory) / d).is_symlink())
        for name in sorted(names):
            p = Path(directory) / name
            if not p.is_symlink() and p.is_file():
                yield p


def local_file(p):
    return p.is_file() and not p.is_symlink()


@lru_cache(maxsize=4096)
def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def select_caption(video, siblings):
    exact = [video.with_suffix(".es.srt"), video.with_suffix(".srt")]
    for p in exact:
        if local_file(p):
            return p
    if sum(p.suffix.lower() == ".mp4" for p in siblings) == 1:
        spanish = [p for p in siblings if p.name.lower().endswith(".es.srt") or p.name == "voice.srt"]
        if len(spanish) == 1:
            return spanish[0]
    return None


def relative(p, root):
    return str(p.relative_to(root)) if p else None


def inventory(video_root, production_root):
    digest.cache_clear()
    video_root, production_root = Path(video_root), Path(production_root)
    for root in (video_root, production_root):
        if not root.is_dir() or root.is_symlink():
            raise ValueError(f"Expected real directory: {root}")
    video_root, production_root = video_root.resolve(), production_root.resolve()
    if video_root.is_relative_to(production_root) or production_root.is_relative_to(video_root):
        raise ValueError("Video and production roots must be separate")

    videos_by_dir = defaultdict(list)
    for p in files(video_root):
        videos_by_dir[p.parent].append(p)

    prod_by_dir = defaultdict(list)
    included = {".mp4", ".srt", ".wav", ".mp3", ".m4a"}
    for p in files(production_root):
        if p.suffix.lower() in included:
            prod_by_dir[p.parent].append(p)

    # Workspaces with actual stems, including incomplete ones. A package/
    # subdirectory may contain the final media and exported SRT.
    by_size, by_srt, sources = defaultdict(list), defaultdict(set), {}
    for folder, items in prod_by_dir.items():
        music = [p for p in items if p.name.lower() in ("music.wav", "music.mp3", "music.m4a")]
        signals = [p for p in items if p.name.lower() in ("chimes.wav", "timer.wav")]
        if not music and not signals:
            continue
        key = relative(folder, production_root)
        # These two edition mixers explicitly consume timer.wav, not the
        # intermediate chimes.wav. Other editions still require review.
        parts = Path(key).parts
        uses_timer = len(parts) == 3 and parts[0] in ("cero01", "enero27-v1") and parts[1] == "work"
        preferred = [p for p in signals if p.name.lower() == "timer.wav"]
        selected = (preferred[0] if uses_timer and len(preferred) == 1
                    else signals[0] if not uses_timer and len(signals) == 1
                    else None)
        siblings = items + prod_by_dir.get(folder / "package", [])
        sources[key] = {"workspace": key,
                        "music_candidates": [relative(p, production_root) for p in music],
                        "signal_candidates": [relative(p, production_root) for p in signals],
                        "selected_signal": relative(selected, production_root),
                        "signal_selection": ("edition_timer" if selected and uses_timer
                                             else "single_candidate" if selected else "needs_review"),
                        "complete_pair": len(music) == 1 and selected is not None}
        for p in siblings:
            name = p.name.lower()
            if p.suffix.lower() == ".mp4":
                by_size[p.stat().st_size].append((key, p))
            if name.endswith(".es.srt") or name == "voice.srt":
                by_srt[digest(p)].add(key)

    rows = []
    for folder, siblings in sorted(videos_by_dir.items()):
        for video in sorted(p for p in siblings if p.suffix.lower() == ".mp4"):
            key = relative(video, video_root)
            caption = select_caption(video, siblings)
            candidates = {}
            size = video.stat().st_size
            for source, match in by_size.get(size, []):
                if digest(video) == digest(match):
                    candidates[source] = "identical_video_sha256"
            if caption:
                for source in by_srt.get(digest(caption), ()):
                    candidates.setdefault(source, "identical_spanish_srt_only")
            matches = [{**sources[source], "evidence": evidence}
                       for source, evidence in sorted(candidates.items())]
            exact = [m for m in matches if m["evidence"] == "identical_video_sha256"]
            if len(exact) > 1:
                status = "ambiguous_video_matches"
            elif len(exact) == 1:
                if exact[0]["complete_pair"] and caption:
                    status = "review_matched_assets"
                elif caption and exact[0]["music_candidates"] and exact[0]["signal_candidates"]:
                    status = "review_ambiguous_stems"
                else:
                    status = "missing_source_assets"
            elif matches:
                status = "review_srt_matches"
            else:
                status = "no_matching_workspace"
            singleton = sum(p.suffix.lower() == ".mp4" for p in siblings) == 1
            language_files = defaultdict(list)
            for p in siblings:
                match = LANG.search(p.name)
                if match and (singleton or p.name.startswith(video.stem + ".")):
                    language_files[match[1].lower()].append(relative(p, video_root))
            metadata = [relative(p, video_root) for p in siblings
                        if (singleton and p.name in ("manifest.json", "description.txt"))
                        or p.name in (video.stem + ".manifest.json", video.stem + ".description.txt")]
            thumbnails = [relative(p, video_root) for p in siblings
                          if p.stem == video.stem and p.suffix.lower() in (".jpg", ".jpeg", ".png")]
            rows.append({"video": key, "bytes": size, "spanish_srt": relative(caption, video_root),
                         "metadata_candidates": metadata, "thumbnail_candidates": thumbnails,
                         "localized_file_candidates": dict(sorted(language_files.items())),
                         "source_matches": matches, "status": status, "publishable": False})
    return {"schema_version": 1, "scope": "local_files_only",
            "source_workspace_count": len(sources), "video_count": len(rows),
            "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
            "videos": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video-root", type=Path, required=True)
    parser.add_argument("--production-root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(inventory(args.video_root, args.production_root), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
