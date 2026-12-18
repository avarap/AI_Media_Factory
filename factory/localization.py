"""Approved source registry and narrow queue contract; inputs never select paths."""
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class Cue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[0-9]{1,6}$")
    start_ms: int = Field(ge=0, le=1800000, strict=True)
    end_ms: int = Field(gt=0, le=1800000, strict=True)
    text: str = Field(min_length=1, max_length=750)


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1]
    status: Literal["DRAFT"]
    job_id: str = Field(min_length=1, max_length=128)
    source_locale: Literal["es"]
    locale: Literal["en"]
    duration_seconds: float = Field(ge=1, le=1800)
    model: str = Field(min_length=1, max_length=100)
    cues: list[Cue] = Field(min_length=1, max_length=180)
    requires_audio_fit_check: Literal[True]


class LocalizationRecipe(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_id: Literal["desde-cero-full"]
    voice: Literal["af_heart", "bf_emma"]
    plan: Plan


def source_files(source_id):
    catalog = json.loads(Path(__file__).with_name("localization_sources.json").read_text())
    source = catalog[source_id]
    return {key: Path(value) for key, value in source.items()}
