"""Regression tests for the per-release delta ledger: check, sync, stats and the closed-ledger chain."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_delta_ledger as ledger  # noqa: E402

CLOSED = "docs/audits/closed-delta.json"


def _git(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", *args],
        cwd=root,
        text=True,
    ).strip()


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="ascii")


def _make_fixture(root: Path) -> set[str]:
    """Accepted payload -> closed ledger at a release commit -> empty current ledger."""
    _git(root, "init", "-q")
    (root / "README.md").write_text("accepted readme\n", encoding="ascii")
    (root / "keep.txt").write_text("unchanged\n", encoding="ascii")
    (root / "old.txt").write_text("to delete\n", encoding="ascii")
    accepted_readme = ledger.sha256_bytes(b"accepted readme\n")
    audit = {
        "inventory": {
            "README.md": accepted_readme,
            "keep.txt": ledger.sha256_bytes(b"unchanged\n"),
            "old.txt": ledger.sha256_bytes(b"to delete\n"),
        },
        "payload_exclusions": [ledger.PACKET_PATH, ledger.ACCEPTANCE_PATH],
        "corrections": {},
        "new_payload_files": {},
    }
    _write_json(root / ledger.PACKET_PATH, audit)
    _write_json(root / ledger.ACCEPTANCE_PATH, {"accepted_revision": "a" * 40})
    # Between acceptance and the release, README.md changed and the closed ledger recorded it.
    (root / "README.md").write_text("release readme\n", encoding="ascii")
    closed = {
        "accepted_revision": "a" * 40,
        "status": "scoped_technical_delta_review",
        "new_maintainer_acceptance": False,
        "review_method": "Closed at the fixture release.",
        "changes": {
            "README.md": {
                "before_sha256": accepted_readme,
                "after_sha256": ledger.sha256_bytes(b"release readme\n"),
                "expression_and_license_review": "Reviewed before the release.",
            }
        },
        "additional_payload_exclusions": [],
    }
    _write_json(root / CLOSED, closed)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "release")
    release = _git(root, "rev-parse", "HEAD")
    current = {
        "accepted_revision": "a" * 40,
        "release_baseline": {"release": "9.9.9", "revision": release, "closed_ledger": CLOSED},
        "reviewed_on": "2026-12-15",
        "status": "scoped_technical_delta_review",
        "new_maintainer_acceptance": False,
        "review_method": "Changes after the fixture release.",
        "changes": {},
    }
    _write_json(root / ledger.DELTA_PATH, current)
    return {"README.md", "keep.txt", "old.txt", ledger.PACKET_PATH, ledger.ACCEPTANCE_PATH, CLOSED, ledger.DELTA_PATH}


def _edit_current(root: Path, change: object) -> None:
    path = root / ledger.DELTA_PATH
    delta = json.loads(path.read_text(encoding="ascii"))
    change(delta)  # type: ignore[operator]
    _write_json(path, delta)


class UpdateDeltaLedgerTests(unittest.TestCase):
    def test_repository_delta_ledger_passes_check(self) -> None:
        self.assertEqual([], ledger.check_ledger(ledger.ROOT))

    def test_repository_ledger_starts_at_the_tagged_release(self) -> None:
        delta = json.loads((ledger.ROOT / ledger.DELTA_PATH).read_text(encoding="ascii"))
        baseline = delta["release_baseline"]
        self.assertEqual("0.19.0", baseline["release"])
        self.assertEqual("33abe1bcfcb6e66e0cc00e14b2d7744b6d76a052", baseline["revision"])
        self.assertEqual("docs/audits/post-acceptance-delta-2026-10-20.json", baseline["closed_ledger"])
        self.assertFalse(delta["new_maintainer_acceptance"])

    def test_sync_handles_add_modify_delete_and_revert_while_preserving_existing_notes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tracked = _make_fixture(root)
            self.assertEqual([], ledger.check_ledger(root, current_files=tracked))

            # Modify README.md, add scripts/new.py, delete old.txt after the release.
            (root / "README.md").write_text("updated readme\n", encoding="ascii")
            (root / "scripts").mkdir()
            (root / "scripts" / "new.py").write_text("x = 1\n", encoding="ascii")
            (root / "old.txt").unlink()
            tracked = (tracked - {"old.txt"}) | {"scripts/new.py"}

            errors = ledger.check_ledger(root, current_files=tracked)
            self.assertEqual(3, len(errors))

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

            delta, summary = ledger.sync_ledger(
                root,
                reason="Reviewed original fixture edit; no third-party text.",
                reviewed_on="2026-12-16",
                method_note="December 16 fixture sync.",
                current_files=tracked,
            )
            self.assertEqual(3, summary.changed_count)
            # Before hashes come from the release commit, not the older accepted payload.
            self.assertEqual(
                ledger.sha256_bytes(b"release readme\n"),
                delta["changes"]["README.md"]["before_sha256"],
            )
            self.assertEqual([], ledger.check_ledger(root, current_files=tracked))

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

            # Revert README.md to the release bytes; sync removes the entry without a reason.
            (root / "README.md").write_text("release readme\n", encoding="ascii")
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
                ledger.sync_ledger(root, reason="Valid ASCII note.", reviewed_on="12/15/2026", current_files=tracked)

            _edit_current(root, lambda d: d.__setitem__("new_maintainer_acceptance", True))
            self.assertTrue(ledger.check_ledger(root, current_files=tracked))
            with self.assertRaisesRegex(ValueError, "new_maintainer_acceptance"):
                ledger.sync_ledger(root, reason="Valid ASCII note.", current_files=tracked)

    def test_release_baseline_is_required_and_must_name_a_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tracked = _make_fixture(root)
            _edit_current(root, lambda d: d.pop("release_baseline"))
            self.assertTrue(any("release_baseline" in e for e in ledger.check_ledger(root, current_files=tracked)))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tracked = _make_fixture(root)
            _edit_current(root, lambda d: d["release_baseline"].__setitem__("revision", "b" * 40))
            self.assertTrue(any("release_baseline" in e for e in ledger.check_ledger(root, current_files=tracked)))

    def test_closed_ledger_must_keep_its_release_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tracked = _make_fixture(root)
            path = root / CLOSED
            closed = json.loads(path.read_text(encoding="ascii"))
            closed["review_method"] += " Edited after closing."
            _write_json(path, closed)
            errors = ledger.check_ledger(root, current_files=tracked)
            self.assertTrue(any("closed ledger" in e for e in errors), errors)

    def test_closed_ledger_must_match_its_release_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tracked = _make_fixture(root)
            # Rewrite history: a release whose closed ledger does not account for a changed file.
            (root / "keep.txt").write_text("changed without a ledger entry\n", encoding="ascii")
            _git(root, "add", "keep.txt")
            _git(root, "commit", "-q", "-m", "bad release")
            bad = _git(root, "rev-parse", "HEAD")
            _edit_current(root, lambda d: d["release_baseline"].__setitem__("revision", bad))
            errors = ledger.check_ledger(root, current_files=tracked)
            self.assertTrue(any("keep.txt" in e and "closed ledger" in e for e in errors), errors)

    def test_stats_groups_generated_and_authored_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_fixture(root)
            _edit_current(root, lambda d: d.__setitem__("changes", {
                "plugins/codex/a.md": {"before_sha256": None, "after_sha256": "1" * 64, "expression_and_license_review": "ok"},
                "dist/claude-ai/a.zip": {"before_sha256": None, "after_sha256": "2" * 64, "expression_and_license_review": "ok"},
                "scripts/a.py": {"before_sha256": None, "after_sha256": "3" * 64, "expression_and_license_review": "ok"},
            }))
            stats = ledger.ledger_stats(root)
            self.assertEqual(3, stats["total_entries"])
            self.assertEqual(2, stats["generated_entries"])
            self.assertEqual(66.7, stats["generated_share_pct"])
            self.assertEqual(1, stats["by_top_level"]["scripts"])


if __name__ == "__main__":
    unittest.main()
