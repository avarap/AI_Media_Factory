"""Validate new MIF editorial briefs. Does not approve or inspect rendered media."""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "config/editorial/mif_growth.json"


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def words(value):
    return isinstance(value, str) and bool(value.strip())


def validate(brief, policy=None):
    if policy is None:
        policy = json.loads(POLICY.read_text(encoding="utf-8"))
    if not isinstance(brief, dict):
        raise ValueError("brief must be an object")
    if brief.get("state") != "DRAFT" or brief.get("publishable") is not False:
        raise ValueError("brief must remain DRAFT")
    if brief.get("language") != policy["language"] or not words(brief.get("title")):
        raise ValueError("Spanish language declaration and title required")
    thumbnail = brief.get("thumbnail")
    if not words(thumbnail) or len(thumbnail.split()) > policy["thumbnail_max_words"]:
        raise ValueError("thumbnail benefit must be brief")
    for key in ("benefit", "hypothesis", "safety_note"):
        if not words(brief.get(key)):
            raise ValueError(f"{key} required")
    duration, segments = brief.get("duration"), brief.get("segments")
    if not number(duration) or duration <= 0 or not isinstance(segments, list) or not segments:
        raise ValueError("invalid timeline")
    end = 0
    for segment in segments:
        if not isinstance(segment, dict):
            raise ValueError("invalid segment")
        a, b = segment.get("start"), segment.get("end")
        if not number(a) or not number(b) or a != end or b <= a or b > duration:
            raise ValueError("timeline must be continuous and bounded")
        if not words(segment.get("visual")) or not words(segment.get("kind")):
            raise ValueError("visual and kind required")
        end = b
    if end != duration:
        raise ValueError("timeline must cover duration")
    fmt = brief.get("format")
    if fmt == "long":
        if not 600 <= duration <= 1500:
            raise ValueError("long duration must be 10–25 min")
        active = next((s for s in segments if s["kind"] in ("warmup", "exercise")), None)
        if active is None or active["start"] >= policy["long_active_start_before_seconds"]:
            raise ValueError("active start must precede 10 seconds")
    elif fmt == "short":
        if not 20 <= duration <= 60:
            raise ValueError("short duration must be 20–60 seconds")
        hook = brief.get("hook")
        if not words(hook) or len(hook.split()) > policy["short_hook_max_words"]:
            raise ValueError("short hook exceeds word limit")
        if segments[0]["kind"] != "error":
            raise ValueError("show error immediately")
        correction = next((s for s in segments if s["kind"] == "correction"), None)
        if correction is None or correction["start"] >= policy["short_response_before_seconds"]:
            raise ValueError("visual correction must start before 5 seconds")
        if not words(correction.get("cue")):
            raise ValueError("correction needs an explicit cue")
    else:
        raise ValueError("invalid format")
    return {"state": "DRAFT", "publishable": False, "brief_pass": True,
            "qa_blockers": ["visual_review", "language_review", "technique_review", "rights_review"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    args = parser.parse_args()
    try:
        result = validate(json.loads(args.brief.read_text(encoding="utf-8")))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Invalid editorial brief: {exc}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
