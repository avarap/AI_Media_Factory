"""Import a curated batch into an existing n8n project; default read-only preflight."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
WF_ROOT = ROOT.parent / "workflows" / "n8n"
ALLOWED_TYPES = {
    "n8n-nodes-base.manualTrigger", "n8n-nodes-base.set", "n8n-nodes-base.code",
    "n8n-nodes-base.httpRequest", "n8n-nodes-base.convertToFile",
    "n8n-nodes-base.splitInBatches", "n8n-nodes-base.stickyNote",
}


def run(*args):
    return subprocess.run(args, check=True, text=True, capture_output=True).stdout.strip()


def batch(revision=None, shorts_only=False):
    if revision is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", revision):
        raise ValueError("Invalid revision (1–32 ASCII letters, digits, _ or -)")
    manifest = json.loads((ROOT / "manifest.json").read_text())
    if manifest["schema_version"] != 1:
        raise ValueError("Unsupported manifest")
    result = []
    filenames = ["10_dispatch_short.json"] if shorts_only else manifest["workflows"]
    for filename in filenames:
        if not re.fullmatch(r"[a-zA-Z0-9_]+\.json", filename):
            raise ValueError("Invalid manifest filename")
        obj = json.loads((WF_ROOT / filename).read_text())
        if obj.get("active") is not False or obj.get("id") or not obj["name"].startswith("MIF · "):
            raise ValueError("Expected new inactive workflow")
        nodes = obj["nodes"]
        if sum(n["type"] == "n8n-nodes-base.manualTrigger" for n in nodes) != 1:
            raise ValueError("Expected one manual trigger")
        for n in nodes:
            if n["type"] not in ALLOWED_TYPES or n.get("credentials"):
                raise ValueError("Unexpected node type or bound credentials")
        if revision is not None:
            obj["name"] += " · " + revision
        obj["id"] = hashlib.sha256(("mif-v2:" + obj["name"]).encode()).hexdigest()[:16]
        result.append((filename, obj))
    if len({o["name"] for _, o in result}) != len(result):
        raise ValueError("Duplicate manifest names")
    if len({o["id"] for _, o in result}) != len(result):
        raise ValueError("Duplicate manifest IDs")
    return result


def index(workflows):
    if not isinstance(workflows, list):
        raise ValueError("Invalid n8n export")
    indexed = {}
    for w in workflows:
        if not isinstance(w.get("id"), str) or w["id"] in indexed:
            raise ValueError("Missing or repeated n8n ID")
        indexed[w["id"]] = w
    return indexed


def check_new(before, incoming):
    names = {w["name"] for w in before.values()}
    for _, w in incoming:
        if w["id"] in before or w["name"] in names:
            raise ValueError("Already exists, no overwrite: " + w["name"])


def verify(before, after, incoming):
    for id_, w in before.items():
        new = after.get(id_)
        if new is None or any(w.get(k) != new.get(k) for k in ("name", "active", "nodes", "connections", "settings")):
            raise ValueError("Existing workflow changed or missing; inspect backup before continuing")
    for _, w in incoming:
        got = after.get(w["id"])
        if not got or got.get("name") != w["name"] or got.get("active") is not False:
            raise ValueError("New workflow missing or active: " + w["name"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shorts-only", action="store_true", help="Import only WF10, excluding the default batch")
    parser.add_argument("--container", default="geekom-n8n")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--revision", help="Create a separately named inactive batch; never overwrite existing workflows")
    parser.add_argument("--apply", action="store_true", help="Import inactive workflows after preflight")
    parser.add_argument("--backup-dir", default=str(Path.home() / "mif-n8n-backups"))
    args = parser.parse_args()
    for s in (args.container, args.project_id):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", s) or s.startswith("-"):
            parser.error("Invalid container or project ID")
    os.umask(0o077)
    incoming = batch(args.revision, args.shorts_only)
    docker = ("docker", "exec", "-u", "node", args.container)
    version = run(*docker, "n8n", "--version")
    help_text = run(*docker, "n8n", "import:workflow", "--help")
    if any(flag not in help_text for flag in ("--separate", "--projectId", "--activeState")):
        raise ValueError("Unsupported CLI; no import attempted")
    print("n8n:", version)
    remote = run(*docker, "mktemp", "-d", "/tmp/mif-n8n.XXXXXXXX")
    if not re.fullmatch(r"/tmp/mif-n8n\.[A-Za-z0-9]+", remote):
        raise ValueError("Unexpected container temp directory")
    try:
        def export(name):
            path = remote + "/" + name
            run(*docker, "n8n", "export:workflow", "--all", "--output=" + path)
            raw = run(*docker, "cat", path)
            return raw, index(json.loads(raw))
        raw, before = export("before.json")
        check_new(before, incoming)
        print("Existing workflows:", len(before))
        for _, w in incoming:
            print("  NEW (inactive):", w["name"], w["id"])
        if not args.apply:
            print("DRY RUN: no workflow imported. Repeat with --apply when reviewed.")
            return
        backup_dir = Path(args.backup_dir).expanduser()
        backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix="mif-before-", dir=backup_dir))
        (backup / "workflows.json").write_text(raw + "\n", encoding="utf-8")
        (backup / "new_ids.json").write_text(json.dumps([{"id": w["id"], "name": w["name"]} for _, w in incoming], indent=2), encoding="utf-8")
        print("Private backup:", backup, flush=True)
        target = remote + "/incoming"
        run(*docker, "mkdir", target)
        with tempfile.TemporaryDirectory(prefix="mif-install-") as tmp:
            for filename, w in incoming:
                path = Path(tmp) / filename
                path.write_text(json.dumps(w, ensure_ascii=False), encoding="utf-8")
                # Only reviewed workflow JSON, no credentials. Container node can read mode 644.
                path.chmod(0o644)
                run("docker", "cp", str(path), args.container + ":" + target + "/" + filename)
        print(run(*docker, "n8n", "import:workflow", "--separate", "--input=" + target,
                  "--projectId=" + args.project_id, "--activeState=false"))
        _, after = export("after.json")
        verify(before, after, incoming)
        print("Verified:", len(incoming), "new inactive workflows; all previous graphs unchanged.")
        print("Move these new workflows to the new folder in n8n UI. No automatic folder move.")
    finally:
        run(*docker, "rm", "-rf", "--", remote)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        # Never echo subprocess output or exported credentials.
        raise SystemExit("Stopped: " + (str(exc) if isinstance(exc, ValueError) else type(exc).__name__))
