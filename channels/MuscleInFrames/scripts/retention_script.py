"""Declarative retention script, hybrid voice cues, SRT, and SEO generator."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

REQUIRED_EXERCISE_COLUMNS = (
    "id",
    "nombre",
    "grupo_muscular",
    "requiere_silla",
    "preparacion",
    "clave_tecnica",
)

REQUIRED_ROUTINE_FIELDS = (
    "titulo_objetivo",
    "restriccion",
    "grupo_muscular",
    "material",
    "musica",
    "playlist_url",
    "next_video_url",
    "ejercicio_ids",
)


def load_exercises(csv_path: Path) -> dict[str, dict[str, str]]:
    """Load and validate the master exercise catalog CSV."""
    with csv_path.open("r", encoding="utf8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError(f"Empty exercise catalog: {csv_path}")
        missing_cols = [c for c in REQUIRED_EXERCISE_COLUMNS if c not in reader.fieldnames]
        if missing_cols:
            raise ValueError(f"Missing columns in {csv_path}: {missing_cols}")

        catalog: dict[str, dict[str, str]] = {}
        for row_num, row in enumerate(reader, start=2):
            ex_id = (row.get("id") or "").strip()
            if not ex_id:
                raise ValueError(f"Missing exercise id at row {row_num} in {csv_path}")
            if ex_id in catalog:
                raise ValueError(f"Duplicate exercise id '{ex_id}' in {csv_path}")
            cleaned = {col: (row.get(col) or "").strip() for col in REQUIRED_EXERCISE_COLUMNS}
            if not cleaned["nombre"]:
                raise ValueError(f"Missing nombre for exercise '{ex_id}' in {csv_path}")
            catalog[ex_id] = cleaned
    if not catalog:
        raise ValueError(f"No exercises found in {csv_path}")
    return catalog


def load_routine(routine_path: Path) -> dict[str, Any]:
    """Load and validate a lightweight routine definition JSON."""
    data = json.loads(routine_path.read_text(encoding="utf8"))
    missing = [field for field in REQUIRED_ROUTINE_FIELDS if field not in data]
    if missing:
        raise ValueError(f"Missing fields in routine {routine_path}: {missing}")
    ejercicios = data["ejercicio_ids"]
    if not isinstance(ejercicios, list) or len(ejercicios) != 4:
        raise ValueError(f"Routine {routine_path} must define exactly 4 ejercicio_ids")
    return data


def _capitalize_first(text: str) -> str:
    return text[:1].upper() + text[1:] if text else ""


def build_template_context(
    routine: dict[str, Any], exercises: dict[str, dict[str, str]]
) -> dict[str, str]:
    """Build the formatting dictionary from routine metadata and catalog entries."""
    context: dict[str, str] = {
        "titulo_objetivo": str(routine["titulo_objetivo"]),
        "restriccion": str(routine["restriccion"]),
        "grupo_muscular": str(routine["grupo_muscular"]),
        "material": str(routine["material"]),
        "musica": str(routine["musica"]),
        "playlist_url": str(routine["playlist_url"]),
        "next_video_url": str(routine["next_video_url"]),
    }
    for idx, ex_id in enumerate(routine["ejercicio_ids"], start=1):
        if ex_id not in exercises:
            raise ValueError(f"Unknown exercise id '{ex_id}' in routine")
        ex = exercises[ex_id]
        prefix = f"e{idx}_"
        context[f"{prefix}id"] = ex["id"]
        context[f"{prefix}nombre"] = ex["nombre"]
        context[f"{prefix}nombre_cap"] = _capitalize_first(ex["nombre"])
        context[f"{prefix}grupo_muscular"] = ex["grupo_muscular"]
        context[f"{prefix}requiere_silla"] = ex["requiere_silla"]
        context[f"{prefix}preparacion"] = ex["preparacion"]
        context[f"{prefix}clave_tecnica"] = ex["clave_tecnica"]
    return context


def validate_cues(cues: list[dict[str, Any]], max_end_sec: float = 901.0) -> None:
    """Validate cue IDs, monotonic non-overlapping timestamps, rates, and text."""
    if not cues:
        raise ValueError("Voice template has no cues")
    seen_ids: set[str] = set()
    prev_end = 0.0
    for idx, cue in enumerate(cues):
        cue_id = str(cue.get("id") or "").strip()
        if not cue_id:
            raise ValueError(f"Cue at index {idx} is missing an id")
        if cue_id in seen_ids:
            raise ValueError(f"Duplicate cue id '{cue_id}'")
        seen_ids.add(cue_id)

        start = float(cue["start_sec"])
        end = float(cue["end_sec"])
        if start < 0.0 or start >= end:
            raise ValueError(f"Invalid cue window for '{cue_id}': {start} -> {end}")
        if start < prev_end:
            raise ValueError(
                f"Overlapping cue '{cue_id}': start_sec={start} < previous end_sec={prev_end}"
            )
        if end > max_end_sec:
            raise ValueError(
                f"Cue '{cue_id}' exceeds max duration ({end} > {max_end_sec})"
            )
        rate = float(cue.get("rate", 1.0))
        if not (0.5 <= rate <= 2.0):
            raise ValueError(f"Invalid rate {rate} for cue '{cue_id}'")
        if not str(cue.get("text") or "").strip():
            raise ValueError(f"Empty text for cue '{cue_id}'")
        prev_end = end


def resolve_cue_audio(
    cue: dict[str, Any],
    brand_clips_dir: Path,
    out_dir: Path,
    voice_overrides_dir: Path | None = None,
) -> tuple[str, Path]:
    """Resolve audio source priority: routine override -> brand clip -> TTS fallback."""
    cue_id = str(cue["id"])
    if voice_overrides_dir is not None:
        override_path = voice_overrides_dir / f"{cue_id}.wav"
        if override_path.is_file():
            return "voicestudio", override_path.resolve()

    audio_file = cue.get("audio_file")
    if audio_file:
        master_path = brand_clips_dir / str(audio_file)
        if master_path.is_file():
            return "voicestudio", master_path.resolve()

    tts_path = out_dir / "tts_clips" / f"{cue_id}.wav"
    return "tts", tts_path.resolve()


def format_srt_timestamp(seconds: float) -> str:
    """Format seconds as SRT timestamp HH:MM:SS,mmm."""
    total_ms = round(seconds * 1000)
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def render_srt(cues: list[dict[str, Any]]) -> str:
    """Render synchronized SRT subtitles from resolved cues."""
    blocks = []
    for idx, cue in enumerate(cues, start=1):
        start_ts = format_srt_timestamp(float(cue["start_sec"]))
        end_ts = format_srt_timestamp(float(cue["end_sec"]))
        blocks.append(f"{idx}\n{start_ts} --> {end_ts}\n{cue['text']}\n")
    return "\n".join(blocks)


def generate_artifacts(
    channel_dir: Path,
    routine_path: Path,
    out_dir: Path,
    voice_overrides_dir: Path | None = None,
) -> dict[str, Path]:
    """Compile voice_cues.json, subtitles.srt, and youtube_metadata.txt."""
    channel_dir = channel_dir.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    exercises = load_exercises(channel_dir / "catalog" / "exercises.csv")
    routine = load_routine(routine_path.resolve())
    context = build_template_context(routine, exercises)

    voice_template = json.loads(
        (channel_dir / "brand" / "channel_voice.json").read_text(encoding="utf8")
    )
    max_duration = float(voice_template.get("duration_sec", 901.0))
    brand_clips_dir = channel_dir / "brand" / "audio_clips"
    overrides_dir = voice_overrides_dir.resolve() if voice_overrides_dir else None

    resolved_cues: list[dict[str, Any]] = []
    for raw_cue in voice_template.get("cues", []):
        rendered_text = str(raw_cue["text"]).format(**context)
        audio_source, resolved_path = resolve_cue_audio(
            raw_cue, brand_clips_dir, out_dir, overrides_dir
        )
        resolved_cues.append(
            {
                "id": str(raw_cue["id"]),
                "start_sec": float(raw_cue["start_sec"]),
                "end_sec": float(raw_cue["end_sec"]),
                "rate": float(raw_cue.get("rate", 1.0)),
                "text": rendered_text,
                "audio_source": audio_source,
                "resolved_audio_path": str(resolved_path),
            }
        )

    validate_cues(resolved_cues, max_end_sec=max_duration)

    voice_cues_path = out_dir / "voice_cues.json"
    voice_cues_payload = {
        "version": voice_template.get("version", "1.0"),
        "duration_sec": max_duration,
        "routine_id": routine.get("id", routine_path.stem),
        "cues": resolved_cues,
    }
    voice_cues_path.write_text(
        json.dumps(voice_cues_payload, ensure_ascii=False, indent=2),
        encoding="utf8",
    )

    srt_path = out_dir / "subtitles.srt"
    srt_path.write_text(render_srt(resolved_cues), encoding="utf8")

    seo_template = (channel_dir / "brand" / "seo_template.md").read_text(encoding="utf8")
    metadata_path = out_dir / "youtube_metadata.txt"
    metadata_path.write_text(seo_template.format(**context), encoding="utf8")

    return {
        "voice_cues": voice_cues_path,
        "subtitles": srt_path,
        "youtube_metadata": metadata_path,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate hybrid voice cues, SRT subtitles, and YouTube SEO metadata."
    )
    parser.add_argument(
        "--channel-dir",
        type=Path,
        required=True,
        help="Path to channels/MuscleInFrames",
    )
    parser.add_argument(
        "--routine",
        type=Path,
        required=True,
        help="Path to routine JSON definition",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        required=True,
        help="Output directory for voice_cues.json, subtitles.srt, and youtube_metadata.txt",
    )
    parser.add_argument(
        "--voice-overrides-dir",
        type=Path,
        default=None,
        help="Optional directory with routine-specific VoiceStudio <cue_id>.wav overrides",
    )
    args = parser.parse_args(argv)
    generate_artifacts(
        channel_dir=args.channel_dir,
        routine_path=args.routine,
        out_dir=args.out_dir,
        voice_overrides_dir=args.voice_overrides_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
