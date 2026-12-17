"""One assigned editorial task. Never dispatch or publish."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

from factory.catalog import approved_moves

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config/hermes"


def read(path):
    return path.read_text(encoding="utf8")


def infer(profile, prompt):
    with tempfile.TemporaryDirectory() as home:
        answer = Path(home) / "answer"
        env = dict(HOME=home, HERMES_HOME=home + "/agent", LANG="C.UTF-8",
                   PATH=str(Path(profile["runtime"]) / ".venv/bin") + ":/usr/bin:/bin")
        subprocess.run(
            [sys.executable, "-I", str(ROOT / "factory/hermes_infer.py"), str(answer)],
            cwd=profile["runtime"], env=env, timeout=profile["timeout"], check=True,
            input=json.dumps(dict(url=profile["ollama"], model=profile["model"], prompt=prompt)),
            text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return json.loads(read(answer))


def prepare(task, profile):
    if not isinstance(task, dict) or set(task) != {"id", "format", "style", "exercise"}:
        raise ValueError("Invalid task")
    if not all(type(v) is str for v in task.values()) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", task["id"]
    ):
        raise ValueError("Invalid fields")
    if task["style"] not in profile["styles"] or task["format"] not in ("Short", "Routine"):
        raise ValueError("Unknown format or style")
    name = approved_moves()[task["exercise"]]["name"]
    draft = dict(task, status="DRAFT", model=profile["model"])
    if task["format"] == "Routine":
        from factory.routines import Routine, compile_routine
        recipe = Routine(title=name, moves=[task["exercise"]], **profile["routine"])
        draft["timeline"] = compile_routine(recipe)
        draft["request"] = dict(idempotency_key="hermes-v1-" + task["id"], recipe=recipe.model_dump())
    return name, draft


def generate(task, state, model=infer):
    profile = json.loads(read(CONFIG / "profile.json"))
    name, draft = prepare(task, profile)
    prompt = "\n".join([read(ROOT / profile["skill"]), read(CONFIG / "prompt.txt"),
                        json.dumps(task, sort_keys=True), name])
    digest = hashlib.sha256((prompt + json.dumps(draft, sort_keys=True)).encode()).hexdigest()
    state.mkdir(parents=True, exist_ok=True)
    target = state / (task["id"] + ".json")
    # Linux advisory lock is released on process death, even during inference.
    import fcntl
    with target.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old = json.loads(read(target)) if target.exists() else {}
        if old and old["digest"] != digest:
            raise ValueError("Task changed, use another ID")
        if old.get("status") == "DRAFT":
            return old
        tmp = target.with_suffix(".tmp")

        def save(data):
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
            os.replace(tmp, target)

        record = dict(id=task["id"], digest=digest, attempts=old.get("attempts", 0))
        while record["attempts"] < profile["attempts"]:
            record.update(status="RUNNING", attempts=record["attempts"] + 1)
            save(record)
            try:
                with urlopen(profile["catalog"], timeout=8) as response:
                    entry = json.load(response)[task["exercise"]]
                if entry["name"] != name or entry["id"] != task["exercise"]:
                    raise ValueError("Catalog mismatch")
                result = model(profile, prompt)
                if (not isinstance(result, dict) or set(result) != {"hook", "hypothesis"}
                        or not all(isinstance(v, str) and v.strip() and len(v) <= 300
                                   for v in result.values()) or len(result["hook"].split()) > 5):
                    raise ValueError("Invalid copy")
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
                save(dict(record, status="FAILED", reason=type(exc).__name__))
                continue
            final = {**record, **draft, **result}
            save(final)
            return final
        if json.loads(read(target))["status"] == "RUNNING":
            save(dict(record, status="FAILED", reason="Interrupted"))
        raise RuntimeError("Attempt limit reached")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    parser.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    print(generate(json.loads(read(args.task)), args.state)["status"])
