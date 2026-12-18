import hashlib
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

from factory import db
from factory.qa import evaluate_ready_gate

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
ROOT = Path(os.environ.get("AMF_OUTPUT_DIR", "/app/out")).resolve()
RENDER = (
    Path(__file__).resolve().parents[1] / "channels/MuscleInFrames/renderer/render.py"
)


def execute(job):
    if job["kind"] == "short_template":
        from factory.short_jobs import execute_short
        return execute_short(job, ROOT)
    if job["kind"] == "localize_audio":
        from factory.localization import LocalizationRecipe, source_files

        recipe = LocalizationRecipe.model_validate(job["recipe"])
        files = source_files(recipe.source_id)
        folder = ROOT / str(job["id"]) / str(job["lease_token"])
        folder.parent.mkdir(parents=True, exist_ok=True)
        plan = recipe.plan.model_dump()
        # Run in a child with the existing lease bound; input is JSON, never shell.
        env = {k: v for k, v in os.environ.items()
               if k not in ("DATABASE_URL", "AMF_API_TOKEN")}
        args = [sys.executable, "-m", "longform.localize_package",
                "--plan", "/dev/stdin", "--library", "/library",
                "--voice", recipe.voice, "--out", str(folder)]
        for key, path in files.items():
            args.extend(["--" + key.replace("_", "-"), str(path)])
        subprocess.run(args, input=json.dumps(plan).encode(), timeout=1050,
                       env=env, check=True)
        result = json.loads((folder / "manifest.json").read_text())
        final = folder / "audio.en.m4a"
        with final.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if result["state"] != "DRAFT" or result["publishable"] is not False or result["file_sha256"] != digest:
            raise ValueError("Invalid localized audio manifest")
        return {"path": str(final.relative_to(ROOT)), "sha256": digest,
                "bytes": final.stat().st_size, "editorial_state": "DRAFT",
                "publishable": False, "qa_blockers": result["qa_blockers"]}
    if job["kind"] in ("workout_fullbody", "workout_hombros", "workout_custom"):
        recipe = job["kind"].removeprefix("workout_")
        folder = ROOT / str(job["id"]) / str(job["lease_token"])
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("DATABASE_URL", "AMF_API_TOKEN")
        }
        subprocess.run(
            [sys.executable, "-m", "longform", recipe, "--output", str(folder)],
            timeout=1050,
            check=True,
            env=env,
            input=json.dumps(job["recipe"]).encode() if recipe == "custom" else None,
        )
        result = json.loads((folder / "manifest.json").read_text())
        path = folder / "workout.mp4"
        with path.open("rb") as src:
            digest = hashlib.file_digest(src, "sha256").hexdigest()
        if (
            result["state"] != "DRAFT"
            or result["recipe"] != recipe
            or result["file_sha256"] != digest
        ):
            raise ValueError("Invalid draft manifest")
        # Renderer output is not trusted as human approval or license evidence.
        captions = folder / "voice.srt"
        captions_ok = False
        if captions.is_file() and captions.stat().st_size:
            with captions.open("rb") as src:
                captions_ok = (
                    hashlib.file_digest(src, "sha256").hexdigest()
                    == result.get("captions_sha256")
                )
        qa = evaluate_ready_gate({
            "sha256": digest,
            "subtitles_present": captions_ok,
            "provenance_manifest_present": True,
        })
        return {
            "qa_blockers": list(qa.blockers),
            "path": str(path.relative_to(ROOT)),
            "sha256": digest,
            "bytes": path.stat().st_size,
            "editorial_state": "DRAFT",
            "publishable": False,
            "seconds": result["elapsed_seconds"],
        }
    if job["kind"] != "render_curl_demo":
        raise ValueError("unsupported job kind")
    path = ROOT / str(job["id"]) / str(job["lease_token"]) / "curl-demo.mp4"
    path.parent.mkdir(parents=True, exist_ok=False)
    subprocess.run(
        [sys.executable, str(RENDER), "--output", str(path)],
        check=True,
        timeout=180,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"],
        check=True,
        timeout=60,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return {
        "path": str(path.relative_to(ROOT)),
        "sha256": digest,
        "bytes": path.stat().st_size,
        "editorial_state": "DRAFT",
        "publishable": False,
    }


def run():
    while True:
        try:
            job = db.claim()
            if not job:
                time.sleep(3)
                continue
            try:
                result = execute(job)
            except (
                subprocess.SubprocessError,
                OSError,
                ValueError,
                KeyError,
                TypeError,
            ) as exc:
                accepted = db.finish(
                    job["id"], job["lease_token"], error=type(exc).__name__
                )
            else:
                accepted = db.finish(job["id"], job["lease_token"], result=result)
            if not accepted:
                logger.warning("Stale lease; output not accepted: %s", job["id"])
        except (db.psycopg.Error, OSError) as exc:
            logger.warning("Worker error: %s", type(exc).__name__)
            time.sleep(10)


if __name__ == "__main__":
    run()

