#!/usr/bin/env python3
"""Offline check that a unified diff describes the head files it ships with.

`git apply` tolerates wrong line numbers and ignores lines left over after a
short hunk header, so a patch can be accepted and still be wrong. This check is
strict: every hunk count and position must match its body and the head file.
"""
from __future__ import annotations

from collections.abc import Mapping
import re

HUNK = re.compile(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')
PREAMBLE = ('diff --git ', 'index ', 'new file mode ', 'deleted file mode ')


def _is_file_header(lines: list[str], at: int) -> bool:
    return lines[at].startswith('--- ') and at + 1 < len(lines) and lines[at + 1].startswith('+++ ')


def hunk_body(diff: str) -> list[str]:
    """Every line except hunk headers, for comparing a patch with its correction."""
    return [line for line in diff.rstrip('\n').split('\n') if not HUNK.match(line)]


def patch_errors(diff: str, head_files: Mapping[str, str]) -> list[str]:
    """Return why `diff` does not describe `head_files`; an empty list means it does."""
    lines = diff.rstrip('\n').split('\n')
    errors: list[str] = []
    path = ''
    offset = 0
    hunks = 0
    at = 0
    while at < len(lines):
        if _is_file_header(lines, at):
            path = lines[at + 1][4:].removeprefix('b/')
            offset = 0
            at += 2
            continue
        match = HUNK.match(lines[at])
        if not match:
            if not lines[at].startswith(PREAMBLE):
                errors.append(f'line {at + 1}: not part of a header or hunk; an earlier count may be short')
            at += 1
            continue
        header = at + 1
        old_start, new_start = int(match[1]), int(match[3])
        old_count = 1 if match[2] is None else int(match[2])
        new_count = 1 if match[4] is None else int(match[4])
        at += 1
        old_lines = 0
        new_side: list[str] = []
        while at < len(lines) and lines[at][:1] in (' ', '+', '-', '\\') and not _is_file_header(lines, at):
            kind = lines[at][0]
            if kind in ' -':
                old_lines += 1
            if kind in ' +':
                new_side.append(lines[at][1:])
            at += 1
        hunks += 1
        where = f'{path or "?"} hunk at line {header}'
        if (old_count, new_count) != (old_lines, len(new_side)):
            errors.append(
                f'{where}: declares -{old_count} +{new_count}, shows -{old_lines} +{len(new_side)}'
            )
        if path not in head_files:
            errors.append(f'{where}: no head file to compare with')
            continue
        # An empty side is numbered by the line before it.
        first = new_start - 1 if new_side else new_start
        if head_files[path].splitlines()[first:first + len(new_side)] != new_side:
            errors.append(f'{where}: new side does not match the head file at line {new_start}')
        expected_old = new_start - offset - (1 if not old_lines and new_side else 0)
        if old_lines and not new_side:
            expected_old += 1
        if old_start != expected_old:
            errors.append(f'{where}: old start {old_start} should be {expected_old}')
        offset += len(new_side) - old_lines
    if not hunks:
        errors.append('patch has no hunks')
    return errors
