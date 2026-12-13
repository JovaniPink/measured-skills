"""Check synthetic architecture fixtures or print one blinded task. No model calls."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
from typing import Any

KIT = Path(__file__).resolve().parents[1] / "evals" / "architecture-continuity-v1"
BASE = {f"AC-{i:02d}" for i in range(1, 13)}
CONTROLS = {
    "AC-01/irrelevant": ("context", "map.md"),
    "AC-03/current": ("context", "map.md"),
    "AC-04/expired": ("files", "exception.md"),
    "AC-09/supplied": ("files", "contract.md"),
}
Record = dict[str, Any]


def unique(pairs: list[tuple[str, Any]]) -> Record:
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("duplicate key in fixture data")
    return result


def load() -> tuple[Record, Record, Record]:
    def read(name: str) -> Record:
        data = json.loads((KIT / name).read_text(encoding="ascii"), object_pairs_hook=unique)
        if not isinstance(data, dict):
            raise ValueError(f"invalid object in {name}")
        return data

    return read("cases.json"), read("fixtures/snapshots.json"), read("oracles/expected.json")


def resolve(snapshots: Record, key: str) -> dict[str, dict[str, str]]:
    if key not in BASE and key not in CONTROLS:
        raise ValueError(f"unknown snapshot {key}")
    base, _, variant = key.partition("/")
    entry = snapshots[base]
    override = entry["variants"][variant] if variant else {}
    if variant:
        group, path = CONTROLS[key]
        if set(override) != {group} or set(override[group]) != {path}:
            raise ValueError(f"{key}: change only {group}/{path}")
        old = entry[group].get(path)
        if old == override[group][path] or (old is None) != (key == "AC-09/supplied"):
            raise ValueError(f"{key}: invalid control")
    return {part: {**entry[part], **override.get(part, {})} for part in ("files", "context")}


def packet(cases: Record, snapshots: Record, key: str, *, structured: bool, context: bool) -> Record:
    snapshot = resolve(snapshots, key)
    task = cases["tasks"][key.split("/")[0]]
    if structured:
        task += " " + cases["structure"]
    result = {"request": task + " " + cases["scope"], "files": snapshot["files"]}
    if context:
        result["map"] = snapshot["context"]
    return result


def digest(value: Record) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def check(cases: Record, snapshots: Record, expected: Record) -> None:
    keys = BASE | set(CONTROLS)
    if cases["execution_authorized"] is not False or cases["status"] != "prepared_not_run":
        raise ValueError("execution must remain disabled")
    if set(cases["tasks"]) != BASE or set(snapshots) != BASE or set(expected) != keys or set(cases["sha256"]) != keys:
        raise ValueError("case coverage mismatch")
    for base, entry in snapshots.items():
        variants = {base + "/" + name for name in entry["variants"]}
        if variants != {key for key in CONTROLS if key.startswith(base + "/")}:
            raise ValueError(f"{base}: unexpected variant coverage")
    for key in sorted(keys):
        snapshot = resolve(snapshots, key)
        if not snapshot["files"] or set(snapshot["context"]) != {"map.md"} or "map.md" in snapshot["files"]:
            raise ValueError(f"{key}: source and context must be separate")
        files = snapshot["files"] | snapshot["context"]
        for path, text in files.items():
            if not re.fullmatch(r"(?:[a-z]+/)*[a-z_]+\.[a-z]+", path) or not text.strip() or not text.endswith("\n"):
                raise ValueError(f"{key}: invalid file {path}")
        oracle = expected[key]
        if not re.fullmatch("[a-z_]+", oracle["verdict"]):
            raise ValueError(f"{key}: missing verdict")
        for field in ("required", "forbidden", "evidence"):
            items = oracle[field]
            if not isinstance(items, list) or not items or not all(isinstance(s, str) and s.strip() for s in items):
                raise ValueError(f"{key}: empty or malformed {field}")
        for ref in oracle["evidence"]:
            source, _, line = ref.rpartition(":")
            if source not in files or not line.isdecimal() or not 1 <= int(line) <= len(files[source].splitlines()):
                raise ValueError(f"{key}: unresolved citation {ref}")
        # Pin both prompt forms, the optional map, and the private-to-grader key.
        content = {
            "plain": packet(cases, snapshots, key, structured=False, context=False),
            "structured": packet(cases, snapshots, key, structured=True, context=True),
            "oracle": oracle,
        }
        if digest(content) != cases["sha256"][key]:
            raise ValueError(f"{key}: changed input or oracle")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--case", choices=sorted(BASE | set(CONTROLS)))
    parser.add_argument("--structured", action="store_true")
    parser.add_argument("--context", action="store_true")
    args = parser.parse_args()
    if args.check and (args.structured or args.context):
        parser.error("select a case to print a task")
    try:
        cases, snapshots, expected = load()
        check(cases, snapshots, expected)
        if args.check:
            print(f"Checked {len(BASE)} cases and {len(CONTROLS)} controls. No behavioral runs.")
        else:
            task = packet(cases, snapshots, args.case, structured=args.structured, context=args.context)
            print(json.dumps(task, sort_keys=True, indent=2))
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
