"""Read-only, process-local index of the MuscleInFrames Filebrowser mount."""
import hashlib
import os
import stat
import re
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

ROOT = Path("/filebrowser-mif")
_lock = Lock()
_cache = {}
_index = {}


def signature(s):
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def open_video(relative):
    # Every component comes from the index. Recheck even if a directory was
    # swapped for a symlink between discovery and the request.
    flags = os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(ROOT, flags)
    try:
        for part in relative.parts[:-1]:
            child = os.open(part, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(relative.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                     dir_fd=directory)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            raise FileNotFoundError
        return os.fdopen(fd, "rb")
    finally:
        os.close(directory)


def companions(files, parent):
    """Recognize title.es.srt or title.en.m4a by name, without opening media."""
    tracks = {}
    for name in files:
        if name.startswith("."):
            continue
        match = re.fullmatch(r"(.+)\.([a-z]{2,3}(?:-[a-z]{2})?)\.(srt|vtt|m4a|wav|mp3)", name, re.I)
        if not match:
            continue
        stem, lang, extension = match.groups()
        try:
            info = os.stat(name, dir_fd=parent, follow_symlinks=False)
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode) and info.st_size:
            key = "subs" if extension.lower() in ("srt", "vtt") else "audio"
            tracks.setdefault(stem, {}).setdefault(key, set()).add(lang.upper())
    return {stem: {k: sorted(v) for k, v in group.items()} for stem, group in tracks.items()}


def scan():
    global _cache, _index
    errors = []
    cache, index, rows = {}, {}, []
    with _lock:
        if not ROOT.is_dir() or ROOT.is_symlink():
            _index, _cache = {}, {}
            return {"available": False, "items": [], "skipped": 0}
        for folder, dirs, files, parent in os.fwalk(ROOT, onerror=errors.append):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            tracks = companions(files, parent)
            for name in sorted(files):
                if name.startswith(".") or not name.lower().endswith(".mp4"):
                    continue
                path = (Path(folder) / name).relative_to(ROOT)
                try:
                    info = os.stat(name, dir_fd=parent, follow_symlinks=False)
                    if not stat.S_ISREG(info.st_mode) or not info.st_size:
                        continue
                    key = signature(info)
                    digest = _cache.get(key) or cache.get(key)
                    if not digest:
                        with open_video(path) as src:
                            digest = hashlib.file_digest(src, "sha256").hexdigest()
                            if signature(os.fstat(src.fileno())) != key:
                                raise OSError("file changed while indexing")
                    cache[key] = digest
                    if digest in index:
                        continue
                    index[digest] = (path, key)
                    rows.append(dict(id=digest, name=path.stem, tracks=tracks.get(path.stem, {}),
                                     folder=str(path.parent)
                                     if path.parent.parts else "", bytes=info.st_size,
                                     modified=datetime.fromtimestamp(info.st_mtime, timezone.utc)))
                except (OSError, ValueError, OverflowError) as exc:
                    errors.append(exc)
        _cache, _index = cache, index
    return dict(available=True, items=sorted(rows, key=lambda x: x["modified"], reverse=True),
                skipped=len(errors))


def video(digest):
    entry = _index.get(digest)
    if entry is None:
        raise FileNotFoundError
    path, key = entry
    src = open_video(path)
    if signature(os.fstat(src.fileno())) != key:
        src.close()
        raise FileNotFoundError
    return src, key[2]
