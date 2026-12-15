"""Regression tests for mechanical delta-ledger checks and synchronization."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_delta_ledger as ledger  # noqa: E402


def _make_fixture(root: Path) -> set[str]:
    audits = root / "docs" / "audits"
    audits.mkdir(parents=True)
    (root / "README.md").write_text("baseline readme\n", encoding="ascii")
    (root / "keep.txt").write_text("unchanged\n", encoding="ascii")
    (root / "old.txt").write_text("to delete\n", encoding="ascii")

    readme_hash = ledger.sha256_bytes((root / "README.md").read_bytes())
    keep_hash = ledger.sha256_bytes((root / "keep.txt").read_bytes())
    old_hash = ledger.sha256_bytes((root / "old.txt").read_bytes())

    audit = {
        "inventory": {
            "README.md": readme_hash,
            "keep.txt": keep_hash,
            "old.txt": old_hash,
            "excluded.json": "0" * 64,
        },
        "payload_exclusions": ["excluded.json"],
        "corrections": {},
        "new_payload_files": {},
    }
    acceptance = {"accepted_revision": "a" * 40}
    delta = {
        "accepted_revision": "a" * 40,
        "reviewed_on": "2026-12-14",
        "status": "scoped_technical_delta_review",
        "new_maintainer_acceptance": False,
        "review_method": "Retain prior per-file reviews.",
        "changes": {},
        "additional_payload_exclusions": ["releases/0.19.0/manifest.json"],
    }
    (root / ledger.PACKET_PATH).write_text(json.dumps(audit, indent=2) + "\n", encoding="ascii")
    (root / ledger.ACCEPTANCE_PATH).write_text(json.dumps(acceptance, indent=2) + "\n", encoding="ascii")
    (root / ledger.DELTA_PATH).write_text(json.dumps(delta, indent=2) + "\n", encoding="ascii")
    return {"README.md", "keep.txt", "old.txt", ledger.DELTA_PATH}


class UpdateDeltaLedgerTests(unittest.TestCase):
    def test_repository_delta_ledger_passes_check(self) -> None:
        self.assertEqual([], ledger.check_ledger(ledger.ROOT))

    def test_sync_handles_add_modify_delete_and_revert_while_preserving_existing_notes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tracked = _make_fixture(root)
            self.assertEqual([], ledger.check_ledger(root, current_files=tracked))

            # Modify README.md, add scripts/new.py, delete old.txt.
            (root / "README.md").write_text("updated readme\n", encoding="ascii")
            (root / "scripts").mkdir()
            (root / "scripts" / "new.py").write_text("x = 1\n", encoding="ascii")
            (root / "old.txt").unlink()
            tracked = {"README.md", "keep.txt", "scripts/new.py", ledger.DELTA_PATH}

            errors = ledger.check_ledger(root, current_files=tracked)
            self.assertEqual(3, len(errors))

            # Dry-run reports changes without writing the ledger.
            before_bytes = (root / ledger.DELTA_PATH).read_bytes()
            _, dry = ledger.sync_ledger(
                root,
                reason="Reviewed original fixture edit; no third-party text.",
                current_files=tracked,
                dry_run=True,
            )
            self.assertEqual(("scripts/new.py",), dry.added)
            self.assertEqual(("README.md",), dry.updated)
            self.assertEqual(("old.txt",), dry.deleted)
            self.assertEqual(before_bytes, (root / ledger.DELTA_PATH).read_bytes())

            # Real sync writes exact hashes and passes check_ledger.
            _, summary = ledger.sync_ledger(
                root,
                reason="Reviewed original fixture edit; no third-party text.",
                reviewed_on="2026-12-15",
                method_note="December 15 fixture sync.",
                current_files=tracked,
            )
            self.assertEqual(3, summary.changed_count)
            self.assertEqual([], ledger.check_ledger(root, current_files=tracked))

            # Add a second new file; verify existing README.md note is preserved verbatim.
            (root / "docs" / "extra.md").write_text("extra\n", encoding="ascii")
            tracked.add("docs/extra.md")
            updated_delta, second = ledger.sync_ledger(
                root,
                reason="Second independent review note.",
                current_files=tracked,
            )
            self.assertEqual(("docs/extra.md",), second.added)
            self.assertEqual(
                "Reviewed original fixture edit; no third-party text.",
                updated_delta["changes"]["README.md"]["expression_and_license_review"],
            )
            self.assertEqual(
                "Second independent review note.",
                updated_delta["changes"]["docs/extra.md"]["expression_and_license_review"],
            )

            # Revert README.md back to baseline; sync removes obsolete delta entry without requiring --reason.
            (root / "README.md").write_text("baseline readme\n", encoding="ascii")
            reverted_delta, third = ledger.sync_ledger(root, current_files=tracked)
            self.assertEqual(("README.md",), third.reverted)
            self.assertNotIn("README.md", reverted_delta["changes"])
            self.assertEqual([], ledger.check_ledger(root, current_files=tracked))

    def test_sync_rejects_missing_or_non_ascii_reason_and_tampered_acceptance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tracked = _make_fixture(root)
            (root / "README.md").write_text("changed\n", encoding="ascii")

            with self.assertRaisesRegex(ValueError, "--reason is required"):
                ledger.sync_ledger(root, current_files=tracked)

            with self.assertRaisesRegex(ValueError, "ASCII"):
                ledger.sync_ledger(root, reason="Non-ASCII \u2014 dash", current_files=tracked)

            with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
                ledger.sync_ledger(
                    root,
                    reason="Valid ASCII note.",
                    reviewed_on="12/15/2026",
                    current_files=tracked,
                )

            delta = json.loads((root / ledger.DELTA_PATH).read_text(encoding="ascii"))
            delta["new_maintainer_acceptance"] = True
            (root / ledger.DELTA_PATH).write_text(json.dumps(delta, indent=2) + "\n", encoding="ascii")
            self.assertTrue(ledger.check_ledger(root, current_files=tracked))
            with self.assertRaisesRegex(ValueError, "new_maintainer_acceptance"):
                ledger.sync_ledger(root, reason="Valid ASCII note.", current_files=tracked)

    def test_stats_groups_generated_and_authored_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_fixture(root)
            delta = json.loads((root / ledger.DELTA_PATH).read_text(encoding="ascii"))
            delta["changes"] = {
                "plugins/codex/a.md": {"before_sha256": None, "after_sha256": "1" * 64, "expression_and_license_review": "ok"},
                "dist/claude-ai/a.zip": {"before_sha256": None, "after_sha256": "2" * 64, "expression_and_license_review": "ok"},
                "scripts/a.py": {"before_sha256": None, "after_sha256": "3" * 64, "expression_and_license_review": "ok"},
            }
            (root / ledger.DELTA_PATH).write_text(json.dumps(delta, indent=2) + "\n", encoding="ascii")
            stats = ledger.ledger_stats(root)
            self.assertEqual(3, stats["total_entries"])
            self.assertEqual(2, stats["generated_entries"])
            self.assertEqual(66.7, stats["generated_share_pct"])
            self.assertEqual(1, stats["by_top_level"]["scripts"])


if __name__ == "__main__":
    unittest.main()
