#!/usr/bin/env python3
"""Create reproducible, individually nested Claude.ai skill archives."""

from __future__ import annotations

import argparse
import hashlib
import tempfile
import zipfile
from pathlib import Path

from cataloglib import ROOT, SKILLS, VERSION, read_skill_metadata


ARCHIVE_TIME = (2026, 1, 1, 0, 0, 0)


def _write_file(archive: zipfile.ZipFile, source: Path, name: str) -> None:
    info = zipfile.ZipInfo(name, ARCHIVE_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    archive.writestr(info, source.read_bytes())


def package(output_dir: Path | None = None) -> list[Path]:
    output_dir = (output_dir or ROOT / "dist" / "claude-ai").resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    for existing in output_dir.glob("*.zip"):
        existing.unlink()
    checksum_file = output_dir / "SHA256SUMS"
    if checksum_file.exists():
        checksum_file.unlink()

    archives: list[Path] = []
    for skill in SKILLS:
        plugin = read_skill_metadata(ROOT / "skills" / skill)["plugin"]
        source_root = ROOT / "plugins" / "claude" / plugin / "skills"
        source = source_root / skill
        if not (source / "SKILL.md").is_file():
            raise FileNotFoundError(f"generate the Claude distribution first: {source}")
        archive_path = output_dir / f"{skill}-{VERSION}.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            for item in sorted(source.rglob("*")):
                if item.is_file():
                    _write_file(archive, item, f"{skill}/{item.relative_to(source).as_posix()}")
        archives.append(archive_path)

    lines = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}" for path in archives]
    checksum_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return archives


def _display_label(path: Path) -> str:
    try:
        return path.absolute().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        try:
            return path.resolve().relative_to(ROOT.resolve()).as_posix()
        except ValueError:
            return path.as_posix()


def check(output_dir: Path | None = None) -> list[str]:
    """Compare packaged archives and SHA256SUMS against a temporary build without writing."""

    raw_target = output_dir if output_dir is not None else ROOT / "dist" / "claude-ai"
    label = _display_label(raw_target)
    if raw_target.is_symlink():
        return [f"{label}: packaged archives directory must not be a symlink"]
    target_dir = raw_target.resolve()
    if not target_dir.is_dir():
        return [f"{label}: missing packaged archives directory"]

    with tempfile.TemporaryDirectory(prefix="measured-skills-claude-ai-") as temporary:
        expected_dir = Path(temporary) / "claude-ai"
        try:
            package(expected_dir)
        except FileNotFoundError as error:
            return [f"{label}: {error}"]

        expected_paths = {
            path.relative_to(expected_dir).as_posix(): path
            for path in sorted(expected_dir.rglob("*"))
            if path.is_file()
        }
        actual_paths: dict[str, Path] = {}
        errors: list[str] = []
        for entry in sorted(target_dir.rglob("*")):
            relative = entry.relative_to(target_dir).as_posix()
            if entry.is_symlink():
                errors.append(f"{label}: unexpected symlink: {relative}")
            elif entry.is_dir():
                errors.append(f"{label}: unexpected directory: {relative}")
            elif entry.is_file():
                actual_paths[relative] = entry

        for relative in sorted(set(expected_paths) - set(actual_paths)):
            errors.append(f"{label}: packaged file missing: {relative}")
        for relative in sorted(set(actual_paths) - set(expected_paths)):
            errors.append(f"{label}: packaged file unexpected: {relative}")
        for relative in sorted(set(expected_paths) & set(actual_paths)):
            if expected_paths[relative].read_bytes() != actual_paths[relative].read_bytes():
                errors.append(f"{label}: packaged file drifted: {relative}")
        return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for Claude.ai skill archives (defaults to dist/claude-ai).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Compare tracked archives and SHA256SUMS against a temporary build without writing.",
    )
    args = parser.parse_args(argv)
    if args.check:
        errors = check(args.output_dir)
        if errors:
            print("\n".join(f"ERROR: {error}" for error in errors))
            return 1
        print("Packaged Claude.ai skill archives match generated Claude distributions.")
        return 0
    archives = package(args.output_dir)
    print(f"Packaged {len(archives)} Claude.ai skill archives.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
