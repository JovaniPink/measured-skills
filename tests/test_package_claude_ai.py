"""Regression tests for non-mutating archive checks, marketplaces, validation, and pin schemas."""

from __future__ import annotations

from contextlib import ExitStack, redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_distributions  # noqa: E402
from cataloglib import VERSION, directory_hashes, skills_by_plugin  # noqa: E402
import check_upstream_freshness  # noqa: E402
import package_claude_ai  # noqa: E402
from schema_validation import validate_instance  # noqa: E402
import validate  # noqa: E402
import validate_catalog  # noqa: E402


class PackageClaudeAiCheckTests(unittest.TestCase):
    def test_check_passes_on_tracked_archives_without_mutating_files(self) -> None:
        dist_dir = ROOT / "dist" / "claude-ai"
        before_hashes = directory_hashes(dist_dir)
        before_mtimes = {
            path.relative_to(dist_dir).as_posix(): path.stat().st_mtime_ns
            for path in sorted(dist_dir.rglob("*"))
            if path.is_file()
        }

        self.assertEqual([], package_claude_ai.check())
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = package_claude_ai.main(["--check"])
        self.assertEqual(0, exit_code)
        self.assertIn("match", output.getvalue().lower())

        after_hashes = directory_hashes(dist_dir)
        after_mtimes = {
            path.relative_to(dist_dir).as_posix(): path.stat().st_mtime_ns
            for path in sorted(dist_dir.rglob("*"))
            if path.is_file()
        }
        self.assertEqual(before_hashes, after_hashes)
        self.assertEqual(before_mtimes, after_mtimes)

    def test_check_fails_on_drift_missing_extra_and_checksum_without_mutating(self) -> None:
        with tempfile.TemporaryDirectory(prefix="claude-ai-check-") as temporary:
            base = Path(temporary).resolve()
            clean = base / "clean"
            archives = package_claude_ai.package(clean)
            self.assertEqual([], package_claude_ai.check(clean))
            sample_zip_name = archives[0].name

            def copy_clean(name: str) -> Path:
                target = base / name
                target.mkdir()
                for item in clean.iterdir():
                    (target / item.name).write_bytes(item.read_bytes())
                return target

            # Drifted archive bytes
            drifted_zip_dir = copy_clean("drifted-zip")
            drifted_zip = drifted_zip_dir / sample_zip_name
            tampered_bytes = drifted_zip.read_bytes() + b"\x00"
            drifted_zip.write_bytes(tampered_bytes)
            errors = package_claude_ai.check(drifted_zip_dir)
            self.assertTrue(
                any("drifted" in error and sample_zip_name in error for error in errors),
                errors,
            )
            self.assertEqual(tampered_bytes, drifted_zip.read_bytes())
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(1, package_claude_ai.main(["--check", "--output-dir", str(drifted_zip_dir)]))
            self.assertIn("ERROR:", output.getvalue())
            self.assertEqual(tampered_bytes, drifted_zip.read_bytes())

            # Drifted SHA256SUMS
            drifted_sums_dir = copy_clean("drifted-sums")
            sums_path = drifted_sums_dir / "SHA256SUMS"
            tampered_sums = sums_path.read_text(encoding="utf-8") + "# drift\n"
            sums_path.write_text(tampered_sums, encoding="utf-8")
            errors = package_claude_ai.check(drifted_sums_dir)
            self.assertTrue(
                any("drifted" in error and "SHA256SUMS" in error for error in errors),
                errors,
            )
            self.assertEqual(tampered_sums, sums_path.read_text(encoding="utf-8"))

            # Missing ZIP archive
            missing_zip_dir = copy_clean("missing-zip")
            (missing_zip_dir / sample_zip_name).unlink()
            errors = package_claude_ai.check(missing_zip_dir)
            self.assertTrue(
                any("missing" in error and sample_zip_name in error for error in errors),
                errors,
            )
            self.assertFalse((missing_zip_dir / sample_zip_name).exists())

            # Missing SHA256SUMS
            missing_sums_dir = copy_clean("missing-sums")
            (missing_sums_dir / "SHA256SUMS").unlink()
            errors = package_claude_ai.check(missing_sums_dir)
            self.assertTrue(
                any("missing" in error and "SHA256SUMS" in error for error in errors),
                errors,
            )
            self.assertFalse((missing_sums_dir / "SHA256SUMS").exists())

            # Extra unexpected archive and file
            extra_dir = copy_clean("extra-files")
            extra_zip = extra_dir / f"unexpected-{VERSION}.zip"
            extra_note = extra_dir / "extra.txt"
            extra_zip.write_bytes(b"stale")
            extra_note.write_text("stale\n", encoding="utf-8")
            errors = package_claude_ai.check(extra_dir)
            self.assertTrue(any("unexpected" in error and extra_zip.name in error for error in errors), errors)
            self.assertTrue(any("unexpected" in error and extra_note.name in error for error in errors), errors)
            self.assertTrue(extra_zip.is_file())
            self.assertTrue(extra_note.is_file())

            # Absent directory is reported without creating it
            absent_dir = base / "absent"
            errors = package_claude_ai.check(absent_dir)
            self.assertEqual(1, len(errors))
            self.assertIn("missing", errors[0])
            self.assertFalse(absent_dir.exists())

            # Symlinked directory is refused without following
            symlink_dir = base / "linked-dir"
            try:
                os.symlink(clean, symlink_dir, target_is_directory=True)
            except OSError:
                return
            errors = package_claude_ai.check(symlink_dir)
            self.assertEqual(1, len(errors))
            self.assertIn("symlink", errors[0])

    def test_ci_workflow_checks_archives_without_mutating(self) -> None:
        workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))
        steps = workflow["jobs"]["validate"]["steps"]
        commands = [
            line.strip()
            for step in steps
            if isinstance(step, dict) and isinstance(step.get("run"), str)
            for line in step["run"].splitlines()
            if line.strip()
        ]
        self.assertIn("python3 scripts/package_claude_ai.py --check", commands)
        self.assertNotIn("python3 scripts/package_claude_ai.py", commands)


class AntigravityMarketplaceValidationTests(unittest.TestCase):
    def test_validate_marketplaces_aligns_with_antigravity_groups(self) -> None:
        all_plugins = skills_by_plugin()
        subset_plugins = {
            plugin: list(skills)
            for plugin, skills in all_plugins.items()
            if plugin != "measured-operations"
        }
        self.assertLess(len(subset_plugins), len(all_plugins))

        with tempfile.TemporaryDirectory(prefix="marketplace-align-") as temporary:
            root = Path(temporary).resolve()
            with patch.object(build_distributions, "antigravity_groups", return_value=subset_plugins):
                codex, claude, antigravity = build_distributions.marketplace_documents()

            paths = (
                (root / ".agents" / "plugins" / "marketplace.json", codex),
                (root / ".claude-plugin" / "marketplace.json", claude),
                (root / ".gemini" / "plugins" / "marketplace.json", antigravity),
            )
            for path, document in paths:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")

            with (
                patch.object(validate_catalog, "ROOT", root),
                patch.object(validate_catalog, "antigravity_groups", return_value=subset_plugins),
            ):
                errors: list[str] = []
                validate_catalog.validate_marketplaces(errors)
                self.assertEqual([], errors)

                # Including an explicit-only pack absent from antigravity_groups must fail.
                _, _, full_antigravity = build_distributions.marketplace_documents()
                (root / ".gemini" / "plugins" / "marketplace.json").write_text(
                    json.dumps(full_antigravity, indent=2) + "\n",
                    encoding="utf-8",
                )
                extra_errors: list[str] = []
                validate_catalog.validate_marketplaces(extra_errors)
                self.assertTrue(
                    any(".gemini/plugins/marketplace.json" in error for error in extra_errors),
                    extra_errors,
                )

                # Duplicate plugin entries with matching length must also fail.
                duplicated = json.loads(json.dumps(antigravity))
                duplicated["plugins"][-1] = dict(duplicated["plugins"][0])
                (root / ".gemini" / "plugins" / "marketplace.json").write_text(
                    json.dumps(duplicated, indent=2) + "\n",
                    encoding="utf-8",
                )
                dup_errors: list[str] = []
                validate_catalog.validate_marketplaces(dup_errors)
                self.assertTrue(
                    any(".gemini/plugins/marketplace.json" in error for error in dup_errors),
                    dup_errors,
                )


class ValidatePipelineGapTests(unittest.TestCase):
    def _run_with_stubs(self, **overrides: object) -> list[str]:
        stubs: dict[str, object] = {
            "validate_all": lambda require_packages=True: [],
            "check_discovery": lambda: [],
            "scan_public_boundary": lambda: [],
            "check_generated": lambda: [],
            "check_claude_ai_packages": lambda: [],
            "check_originality": lambda: [],
            "check_repository_independence": lambda: [],
            "evaluate_gate_fixtures": lambda: [],
            "STUDY_KITS": {},
            "check_review_comparison": lambda: [],
            "check_upstream_freshness": lambda online=False: ([], {}),
            "check_private_overlay": lambda path, check_only=True: [],
            "check_delta_ledger": lambda root: [],
            **overrides,
        }
        with ExitStack() as stack:
            for name, value in stubs.items():
                stack.enter_context(patch.object(validate, name, value))
            return validate.run()

    def test_validate_run_reports_delta_ledger_and_package_drift(self) -> None:
        self.assertEqual([], self._run_with_stubs())

        ledger_errors = self._run_with_stubs(
            check_delta_ledger=lambda root: ["scripts/validate.py: sha256 mismatch against delta ledger"]
        )
        self.assertEqual(["scripts/validate.py: sha256 mismatch against delta ledger"], ledger_errors)

        def fail_ledger(_root: Path) -> list[str]:
            raise ValueError("corrupt delta ledger")

        exception_errors = self._run_with_stubs(check_delta_ledger=fail_ledger)
        self.assertEqual(["delta ledger: corrupt delta ledger"], exception_errors)

        package_errors = self._run_with_stubs(
            check_claude_ai_packages=lambda: ["dist/claude-ai: packaged file drifted: verify-claims-0.19.0.zip"]
        )
        self.assertEqual(["dist/claude-ai: packaged file drifted: verify-claims-0.19.0.zip"], package_errors)


class UpstreamPinsSchemaTests(unittest.TestCase):
    def test_upstream_pins_and_schema_match_catalog_version(self) -> None:
        schema = json.loads((ROOT / "catalog" / "upstream-pins-schema.json").read_text(encoding="utf-8"))
        pins = json.loads((ROOT / "catalog" / "upstream-pins.json").read_text(encoding="utf-8"))
        self.assertEqual(VERSION, schema["properties"]["catalog_version"]["const"])
        self.assertEqual(VERSION, pins["catalog_version"])
        self.assertEqual([], validate_instance(pins, schema))

    def test_refresh_pins_output_validates_against_upstream_pins_schema(self) -> None:
        schema = json.loads((ROOT / "catalog" / "upstream-pins-schema.json").read_text(encoding="utf-8"))
        sample_urls = [
            "https://agent-plugins.org/specification",
            "https://agentskills.io/specification",
        ]
        with tempfile.TemporaryDirectory(prefix="refresh-pins-schema-") as temporary:
            output = Path(temporary) / "upstream-pins.json"
            with (
                patch.object(check_upstream_freshness, "source_urls", return_value=sample_urls),
                patch.object(
                    check_upstream_freshness,
                    "_fetch_marker",
                    return_value=("content-sha256", "a" * 64),
                ),
            ):
                written_path = check_upstream_freshness.refresh_pins(output)
            document = json.loads(written_path.read_text(encoding="utf-8"))
        self.assertEqual(VERSION, document["catalog_version"])
        self.assertEqual([], validate_instance(document, schema))


if __name__ == "__main__":
    unittest.main()
