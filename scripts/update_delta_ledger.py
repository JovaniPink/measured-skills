#!/usr/bin/env python3
"""Check, inspect, or mechanically sync the post-acceptance delta ledger.

Standard-library only. Computes SHA-256 digests from the preserved baseline and
current working files while preserving existing per-file review notes and the
scoped technical-delta authority boundary (new_maintainer_acceptance stays
false). Does not touch Git history, remote services, or generated packages.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PACKET_PATH = "docs/audits/originality-approval-2026-10-20.json"
ACCEPTANCE_PATH = "docs/audits/originality-acceptance-0.18.0.json"
DELTA_PATH = "docs/audits/post-acceptance-delta-2026-10-20.json"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class SyncSummary:
    added: tuple[str, ...]
    updated: tuple[str, ...]
    deleted: tuple[str, ...]
    reverted: tuple[str, ...]

    @property
    def changed_count(self) -> int:
        return len(self.added) + len(self.updated) + len(self.deleted) + len(self.reverted)


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return data


def baseline_inventory(audit: dict[str, Any]) -> dict[str, str]:
    """Reconstruct the accepted baseline file-to-SHA256 inventory."""
    inventory = audit.get("inventory")
    exclusions = audit.get("payload_exclusions")
    corrections = audit.get("corrections")
    new_files = audit.get("new_payload_files")
    if (
        not isinstance(inventory, dict)
        or not isinstance(exclusions, list)
        or not isinstance(corrections, dict)
        or not isinstance(new_files, dict)
    ):
        raise ValueError("originality approval packet is missing required inventory fields")
    result: dict[str, str] = {str(k): str(v) for k, v in inventory.items()}
    for path in exclusions:
        result.pop(str(path), None)
    for mapping in (corrections, new_files):
        for key, value in mapping.items():
            result[str(key)] = str(value)
    return result


def excluded_paths(audit: dict[str, Any], delta: dict[str, Any], delta_relpath: str = DELTA_PATH) -> set[str]:
    exclusions = set(str(p) for p in audit.get("payload_exclusions", []))
    additional = set(str(p) for p in delta.get("additional_payload_exclusions", []))
    return exclusions | additional | {delta_relpath}


def git_tracked_files(root: Path, include_untracked: bool = False) -> set[str]:
    tracked_raw = subprocess.check_output(["git", "ls-files"], cwd=root, text=True)
    paths = {line for line in tracked_raw.splitlines() if line}
    if include_untracked:
        others_raw = subprocess.check_output(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=root,
            text=True,
        )
        paths.update(line for line in others_raw.splitlines() if line)
    return paths


def validate_header(delta: dict[str, Any], acceptance: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if delta.get("accepted_revision") != acceptance.get("accepted_revision"):
        errors.append("delta accepted_revision does not match originality acceptance record")
    if delta.get("status") != "scoped_technical_delta_review":
        errors.append("delta status must remain scoped_technical_delta_review")
    if delta.get("new_maintainer_acceptance") is not False:
        errors.append("delta must not assert new_maintainer_acceptance")
    method = delta.get("review_method")
    if not isinstance(method, str) or not method.strip() or not method.isascii():
        errors.append("delta review_method must be a non-empty ASCII string")
    changes = delta.get("changes")
    if not isinstance(changes, dict):
        errors.append("delta changes must be a path-keyed JSON object")
    return errors


def current_digests(root: Path, current_files: set[str], excluded: set[str]) -> dict[str, str]:
    digests: dict[str, str] = {}
    for rel in sorted(current_files - excluded):
        full = root / rel
        if full.is_file():
            digests[rel] = sha256_bytes(full.read_bytes())
    return digests


def check_ledger(
    root: Path = ROOT,
    current_files: set[str] | None = None,
    include_untracked: bool = False,
) -> list[str]:
    """Verify the delta ledger matches baseline + current files with no drift."""
    audit = load_json(root / PACKET_PATH)
    acceptance = load_json(root / ACCEPTANCE_PATH)
    delta = load_json(root / DELTA_PATH)
    errors = validate_header(delta, acceptance)
    if errors:
        return errors

    baseline = baseline_inventory(audit)
    excluded = excluded_paths(audit, delta)
    files = git_tracked_files(root, include_untracked=include_untracked) if current_files is None else set(current_files)
    live = current_digests(root, files, excluded)
    changes: dict[str, Any] = delta["changes"]

    expected_current: dict[str, str | None] = dict(baseline)
    for path, record in changes.items():
        if not isinstance(record, dict):
            errors.append(f"{path}: delta entry must be a JSON object")
            continue
        if path in excluded:
            errors.append(f"{path}: excluded payload path must not appear in changes")
            continue
        expected_before = baseline.get(path)
        if record.get("before_sha256") != expected_before:
            errors.append(f"{path}: before_sha256 does not match accepted baseline")
        review = record.get("expression_and_license_review")
        if not isinstance(review, str) or not review.strip() or not review.isascii():
            errors.append(f"{path}: expression_and_license_review must be non-empty ASCII text")
        after = record.get("after_sha256")
        if after is not None and not isinstance(after, str):
            errors.append(f"{path}: after_sha256 must be a hex digest or null")
            continue
        if expected_before is not None and after == expected_before:
            errors.append(f"{path}: obsolete delta entry matches baseline unchanged")
        expected_current[path] = after

    for path, expected_hash in sorted(expected_current.items()):
        if path in excluded:
            continue
        actual_hash = live.get(path)
        if expected_hash is None:
            if actual_hash is not None:
                errors.append(f"{path}: recorded as deleted but file exists")
        elif actual_hash is None:
            errors.append(f"{path}: missing from working tree; record deletion or restore file")
        elif actual_hash != expected_hash:
            errors.append(f"{path}: sha256 mismatch against delta ledger")

    unknown = sorted(set(live) - set(expected_current))
    for path in unknown:
        errors.append(f"{path}: tracked file missing from delta ledger")

    return errors


def _validate_ascii_note(label: str, text: str) -> str:
    cleaned = text.strip()
    if not cleaned:
        raise ValueError(f"{label} must be non-empty")
    if not cleaned.isascii():
        raise ValueError(f"{label} must contain ASCII characters only")
    return cleaned


def sync_ledger(
    root: Path = ROOT,
    *,
    reason: str | None = None,
    reviewed_on: str | None = None,
    method_note: str | None = None,
    current_files: set[str] | None = None,
    include_untracked: bool = False,
    dry_run: bool = False,
) -> tuple[dict[str, Any], SyncSummary]:
    """Synchronize delta ledger hashes for added, modified, deleted, or reverted files."""
    audit = load_json(root / PACKET_PATH)
    acceptance = load_json(root / ACCEPTANCE_PATH)
    delta = load_json(root / DELTA_PATH)
    header_errors = validate_header(delta, acceptance)
    if header_errors:
        raise ValueError("; ".join(header_errors))

    if reviewed_on is not None and not DATE_RE.fullmatch(reviewed_on):
        raise ValueError("reviewed_on must use YYYY-MM-DD format")
    validated_reason = _validate_ascii_note("reason", reason) if reason is not None else None
    validated_method = _validate_ascii_note("method_note", method_note) if method_note is not None else None

    baseline = baseline_inventory(audit)
    excluded = excluded_paths(audit, delta)
    files = git_tracked_files(root, include_untracked=include_untracked) if current_files is None else set(current_files)
    live = current_digests(root, files, excluded)

    changes: dict[str, dict[str, Any]] = dict(delta["changes"])
    added: list[str] = []
    updated: list[str] = []
    deleted: list[str] = []
    reverted: list[str] = []

    all_paths = sorted((set(baseline) | set(live) | set(changes)) - excluded)
    for path in all_paths:
        before = baseline.get(path)
        after = live.get(path)
        existing = changes.get(path)

        if before == after:
            if path in changes:
                del changes[path]
                reverted.append(path)
            continue

        if (
            existing is not None
            and existing.get("before_sha256") == before
            and existing.get("after_sha256") == after
            and isinstance(existing.get("expression_and_license_review"), str)
            and existing["expression_and_license_review"].strip()
            and existing["expression_and_license_review"].isascii()
        ):
            continue

        if validated_reason is None:
            raise ValueError(
                f"{path}: --reason is required when adding or updating a delta entry"
            )

        changes[path] = {
            "before_sha256": before,
            "after_sha256": after,
            "expression_and_license_review": validated_reason,
        }
        if after is None:
            deleted.append(path)
        elif before is None and existing is None:
            added.append(path)
        else:
            updated.append(path)

    delta["changes"] = changes
    summary = SyncSummary(
        added=tuple(added),
        updated=tuple(updated),
        deleted=tuple(deleted),
        reverted=tuple(reverted),
    )

    if summary.changed_count > 0 or validated_method is not None or reviewed_on is not None:
        if reviewed_on is not None:
            delta["reviewed_on"] = reviewed_on
        if validated_method is not None:
            existing_method = str(delta["review_method"]).rstrip()
            if validated_method not in existing_method:
                delta["review_method"] = f"{existing_method} {validated_method}"

    if not dry_run and (summary.changed_count > 0 or validated_method is not None or reviewed_on is not None):
        encoded = json.dumps(delta, indent=2, ensure_ascii=True) + "\n"
        (root / DELTA_PATH).write_text(encoded, encoding="ascii")

    return delta, summary


def ledger_stats(root: Path = ROOT) -> dict[str, Any]:
    """Summarize delta ledger entry counts and size by top-level subtree."""
    path = root / DELTA_PATH
    raw = path.read_bytes()
    delta = json.loads(raw.decode("utf-8"))
    changes = delta.get("changes", {})
    if not isinstance(changes, dict):
        raise ValueError("delta changes must be a JSON object")
    by_root: dict[str, int] = {}
    for rel in changes:
        top = rel.split("/", 1)[0] if "/" in rel else "(root)"
        by_root[top] = by_root.get(top, 0) + 1
    generated_count = by_root.get("plugins", 0) + by_root.get("dist", 0)
    return {
        "ledger_path": DELTA_PATH,
        "size_bytes": len(raw),
        "total_entries": len(changes),
        "generated_entries": generated_count,
        "generated_share_pct": round((generated_count / len(changes)) * 100, 1) if changes else 0.0,
        "by_top_level": dict(sorted(by_root.items(), key=lambda item: (-item[1], item[0]))),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Verify delta ledger against working tree.")
    mode.add_argument("--stats", action="store_true", help="Print entry counts and size by top-level subtree.")
    mode.add_argument("--sync", action="store_true", help="Update delta ledger hashes for changed files.")
    parser.add_argument("--reason", help="ASCII expression and license review note for newly added or changed files.")
    parser.add_argument("--reviewed-on", help="Optional YYYY-MM-DD review date to record on sync.")
    parser.add_argument("--method-note", help="Optional ASCII note appended to review_method on sync.")
    parser.add_argument("--include-untracked", action="store_true", help="Include untracked non-ignored files.")
    parser.add_argument("--dry-run", action="store_true", help="Preview --sync changes without writing the ledger.")
    args = parser.parse_args(argv)

    try:
        if args.check:
            errors = check_ledger(ROOT, include_untracked=args.include_untracked)
            if errors:
                print("\n".join(f"ERROR: {err}" for err in errors))
                return 1
            print("Delta ledger matches accepted baseline and working tree.")
            return 0
        if args.stats:
            print(json.dumps(ledger_stats(ROOT), indent=2))
            return 0
        _, summary = sync_ledger(
            ROOT,
            reason=args.reason,
            reviewed_on=args.reviewed_on,
            method_note=args.method_note,
            include_untracked=args.include_untracked,
            dry_run=args.dry_run,
        )
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    action = "Would sync" if args.dry_run else "Synced"
    print(
        f"{action} delta ledger: {len(summary.added)} added, "
        f"{len(summary.updated)} updated, {len(summary.deleted)} deleted, "
        f"{len(summary.reverted)} reverted."
    )
    for label, items in (
        ("added", summary.added),
        ("updated", summary.updated),
        ("deleted", summary.deleted),
        ("reverted", summary.reverted),
    ):
        for item in items:
            print(f"  {label}: {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
