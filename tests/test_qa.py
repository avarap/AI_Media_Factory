import unittest

from factory.qa import evaluate_ready_gate


def _valid_manifest():
    digest = "a" * 64
    return {
        "sha256": digest,
        "technique_reviewed_hash": digest,
        "human_approved_hash": digest,
        "audio_license_status": "verified",
        "audio_license_ref": "CC-BY-4.0:track-01",
        "subtitles_present": True,
        "provenance_manifest_present": True,
    }


class QAGateTests(unittest.TestCase):
    def test_valid_manifest_is_ready(self):
        decision = evaluate_ready_gate(_valid_manifest())
        self.assertTrue(decision.ready)
        self.assertEqual(decision.blockers, ())
        self.assertEqual(decision.checked_sha256, "a" * 64)

    def test_stale_hash_blocks_ready(self):
        manifest = _valid_manifest()
        manifest["human_approved_hash"] = "b" * 64
        decision = evaluate_ready_gate(manifest)
        self.assertFalse(decision.ready)
        self.assertIn("human_approval_hash_mismatch", decision.blockers)

    def test_unverified_license_and_missing_artifacts_block_ready(self):
        manifest = _valid_manifest()
        manifest["audio_license_status"] = "pending"
        manifest["subtitles_present"] = False
        manifest["provenance_manifest_present"] = False
        decision = evaluate_ready_gate(manifest)
        self.assertFalse(decision.ready)
        self.assertEqual(
            set(decision.blockers),
            {
                "audio_license_not_verified",
                "missing_subtitles",
                "missing_provenance_manifest",
            },
        )

    def test_artifact_flags_require_literal_true(self):
        for field, blocker in (("subtitles_present", "missing_subtitles"), ("provenance_manifest_present", "missing_provenance_manifest")):
            for value in ("false", "true", 1, [], {}, None, False):
                with self.subTest(field=field, value=value):
                    manifest = _valid_manifest()
                    manifest[field] = value
                    decision = evaluate_ready_gate(manifest)
                    self.assertFalse(decision.ready)
                    self.assertIn(blocker, decision.blockers)

    def test_license_reference_requires_nonblank_string(self):
        for value in (True, 123, ["license"], " ", None):
            with self.subTest(value=value):
                manifest = _valid_manifest()
                manifest["audio_license_ref"] = value
                self.assertIn("audio_license_not_verified", evaluate_ready_gate(manifest).blockers)

    def test_digest_rejects_trailing_newline(self):
        manifest = _valid_manifest()
        for field in ("sha256", "technique_reviewed_hash", "human_approved_hash"):
            manifest[field] += "\n"
        self.assertIn("missing_or_invalid_sha256", evaluate_ready_gate(manifest).blockers)
