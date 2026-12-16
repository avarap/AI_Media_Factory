"""Publishing QA and licensing gates before marking an episode READY."""

from dataclasses import dataclass
import re

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class QADecision:
    ready: bool
    blockers: tuple[str, ...]
    checked_sha256: str


def evaluate_ready_gate(manifest: dict) -> QADecision:
    """Return whether a rendered piece can transition to READY."""
    blockers: list[str] = []
    sha256 = str(manifest.get("sha256") or "").lower()
    if not SHA256_RE.fullmatch(sha256):
        blockers.append("missing_or_invalid_sha256")

    if manifest.get("technique_reviewed_hash") != sha256 or not sha256:
        blockers.append("technique_review_hash_mismatch")

    if manifest.get("human_approved_hash") != sha256 or not sha256:
        blockers.append("human_approval_hash_mismatch")

    license_status = manifest.get("audio_license_status")
    license_ref = manifest.get("audio_license_ref")
    if license_status != "verified" or not isinstance(license_ref, str) or not license_ref.strip():
        blockers.append("audio_license_not_verified")

    if manifest.get("subtitles_present") is not True:
        blockers.append("missing_subtitles")

    if manifest.get("provenance_manifest_present") is not True:
        blockers.append("missing_provenance_manifest")

    return QADecision(
        ready=not blockers,
        blockers=tuple(blockers),
        checked_sha256=sha256,
    )
