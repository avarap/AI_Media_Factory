"""Allowlisted Short recipes: same snapshot and queue for Estudio and n8n."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from factory.qa import evaluate_ready_gate

ROOT = Path(__file__).resolve().parents[1]
Template = Literal["wall-cta-v1", "wall-checks-v2"]


class ShortSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_id: Template | Literal["challenge-v3"]
    exercise: Literal["wall", "squat"] = "wall"
    reps: int = Field(default=3, ge=2, le=4, strict=True)
    hud: Literal["checks", "counter"] = "checks"
    vox: Literal["es", "en"] | None = None
    narration: bool = Field(default=True, strict=True)

    @model_validator(mode="after")
    def fixed_templates(self):
        if self.template_id != "challenge-v3" and self.model_fields_set != {"template_id"}:
            raise ValueError("Fixed template")
        if self.vox and (self.exercise != "wall" or self.reps != 3 or not self.narration):
            raise ValueError("Vox requires narrated 3 × wall")
        return self


CLIP = ROOT / "channels/MuscleInFrames/brand/audio_clips/coach-wall-3-es.wav"


def coach_profile():
    return json.loads((ROOT / "config/shorts/wall-coach-es-v1.json").read_text())


def coach_available():
    try:
        return (not CLIP.is_symlink() and CLIP.is_file() and CLIP.stat().st_size == 576078
                and sha(CLIP) == coach_profile()["sha256"])
    except OSError:
        return False


def challenge(s):
    from factory.catalog import approved_moves
    if s.exercise not in approved_moves():
        raise ValueError("Exercise not approved")
    data = json.loads((ROOT / "config/shorts/challenge-v3.json").read_text())
    name = data["moves"][s.exercise]
    title = f"{s.reps} × {name}"
    hook = data["hook"].format(count=data["numbers"][s.reps-1].lower(), exercise=name.lower())
    speech = [[0, hook]] + [[4*(i+1), "¡"+data["numbers"][i]+"!"] for i in range(s.reps)]
    cfg = dict(source=s.template_id, exercise=s.exercise, fps=24, duration=s.reps*4+2,
               hud=s.hud, reps=s.reps, voice=data["voice"] if s.narration else None,
               lang="es", speed=1.03, beats={}, speech=speech if s.narration else [],
               cues=[data["cue"]], title=title)
    if s.vox:
        profile = json.loads((ROOT / "config/shorts/wall-vox-v1.json").read_text())
        title = profile[s.vox]["title"]
        cfg.update(title=title, voice=profile["profile"], duration=profile["duration"],
                   step_frames=profile["step_frames"], lang=s.vox, speech=[],
                   vox=dict(starts=profile["starts"], lines=profile[s.vox]["lines"]))
    elif s.exercise == "wall" and s.reps == 3 and (not s.narration or coach_available()):
        profile = coach_profile()
        cfg.update(duration=profile["duration"], step_frames=profile["step_frames"], speech=[])
        if s.narration:
            cfg.update(voice=profile["voice"], coach=profile)
    return dict(template_id=s.template_id, selection=s.model_dump(exclude_none=True), title=title,
                hud=s.hud, config=cfg, draft=dict(id=s.template_id, status="DRAFT", exercise=s.exercise))


def snapshot(selection: ShortSelection) -> dict:
    if selection.template_id == "challenge-v3":
        return challenge(selection)
    filename = ROOT / "config" / "shorts" / (selection.template_id + ".json")
    recipe = json.loads(filename.read_text(encoding="utf-8"))
    cfg, draft = recipe["config"], recipe["draft"]
    if (recipe["id"] != selection.template_id or cfg["source"] != recipe["id"]
            or draft["id"] != recipe["id"] or draft["status"] != "DRAFT"
            or cfg["exercise"] != "wall" or draft["exercise"] != "wall"
            or cfg["hud"] != recipe["hud"] or cfg["fps"] != 24
            or cfg["duration"] != 12):
        raise ValueError("Invalid Short template")
    return {"template_id": selection.template_id, "title": recipe["title"],
            "hud": recipe["hud"], "config": cfg, "draft": draft}


def templates():
    from typing import get_args
    profiles = [snapshot(ShortSelection(template_id=k)) for k in get_args(Template)]
    return [{"template_id": r["template_id"], "title": r["title"],
             "hud": r["hud"], "duration": r["config"]["duration"]} for r in profiles]


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def execute_short(job, output_root):
    recipe = job["recipe"]
    expected = snapshot(ShortSelection.model_validate(recipe.get("selection", {"template_id": recipe["template_id"]})))
    if recipe != expected:
        raise ValueError("Short snapshot no longer matches immutable template")
    folder = output_root / str(job["id"]) / str(job["lease_token"])
    folder.mkdir(parents=True, exist_ok=False)
    for name in ("config", "draft"):
        target = "recipe.json" if name == "config" else "draft.json"
        (folder / target).write_text(json.dumps(recipe[name], ensure_ascii=False), encoding="utf-8")
    env = {k: v for k, v in os.environ.items()
           if k not in ("DATABASE_URL", "AMF_API_TOKEN", "AMF_MIGRATION_URL", "WAIT_FOR_N8N")}
    env["PYTHONPATH"] = str(ROOT)
    subprocess.run([sys.executable, "-m", "factory.wall_short", "--final-only"],
                   cwd=folder, env=env, timeout=1050 if recipe["config"].get("vox") else 600, check=True)
    report = json.loads((folder / "qa.json").read_text())
    video, captions = folder / "short.mp4", folder / ("captions.en.srt" if recipe["config"].get("lang") == "en" else "captions.es.srt")
    digest = sha(video)
    if (report.get("status") != "DRAFT" or report.get("source") != recipe["template_id"]
            or report.get("sha256") != digest
            or report.get("duration") != recipe["config"]["duration"]
            or report.get("frames") != recipe["config"]["duration"] * recipe["config"]["fps"]
            or report.get("recipe") != sha(folder / "recipe.json")
            or not captions.stat().st_size or report.get("captions") != sha(captions)):
        raise ValueError("Short QA report mismatch")
    qa = evaluate_ready_gate({"sha256": digest, "subtitles_present": True,
                             "provenance_manifest_present": True})
    return {"path": str(video.relative_to(output_root)), "sha256": digest,
            "bytes": video.stat().st_size, "editorial_state": "DRAFT",
            "publishable": False, "qa_blockers": list(qa.blockers)}
