#!/usr/bin/env python3
"""Run the complete deterministic repository validation suite."""

from __future__ import annotations

import subprocess

from behavior_study import STUDY_KITS, check_manifest, load_manifest
from cataloglib import ROOT
from check_generated import check as check_generated
from check_originality import check as check_originality
from check_public_boundary import scan as scan_public_boundary
from check_repository_independence import check as check_repository_independence
from check_upstream_freshness import check as check_upstream_freshness
from discovery import check as check_discovery
from evaluate_gate_fixtures import evaluate as evaluate_gate_fixtures
from package_claude_ai import check as check_claude_ai_packages
from review_comparison import check_kit as check_review_comparison
from sync_private_overlay import sync as check_private_overlay
from update_delta_ledger import check_ledger as check_delta_ledger
from validate_catalog import validate_all


def run() -> list[str]:
    errors = validate_all(require_packages=True)
    errors.extend(check_discovery())
    errors.extend(scan_public_boundary())
    errors.extend(check_generated())
    errors.extend(check_claude_ai_packages())
    errors.extend(check_originality())
    errors.extend(check_repository_independence())
    errors.extend(evaluate_gate_fixtures())
    for kit in STUDY_KITS.values():
        errors.extend(check_manifest(load_manifest(kit / "study.json")))
    errors.extend(check_review_comparison())
    freshness_errors, _ = check_upstream_freshness(online=False)
    errors.extend(freshness_errors)
    errors.extend(
        check_private_overlay(ROOT / "examples" / "private-overlay", check_only=True)
    )
    try:
        errors.extend(check_delta_ledger(ROOT))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        errors.append(f"delta ledger: {error}")
    return errors


def main() -> int:
    errors = run()
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors))
        return 1
    print("All deterministic catalog validations passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
