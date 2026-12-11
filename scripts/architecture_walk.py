"""Render the reviewed C4 views, verify a pinned archive or flag changed inputs."""
from __future__ import annotations

import argparse
from functools import cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from textwrap import dedent
from typing import Any
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "docs/architecture-model"
PAGE = DIR / "walkthrough.md"
BASE = "https://github.com/JovaniPink/measured-skills"
MEMBER = "choose-workflow/references/workflow-index.md"
INDEX = "skills/" + MEMBER
COPY = "plugins/claude/measured-workflows/" + INDEX
ZIP = "dist/claude-ai/choose-workflow-0.19.0.zip"
SUMS = "dist/claude-ai/SHA256SUMS"
Model = dict[str, Any]
# Rows follow the same identities and directions even if display labels change.
PATH = ("registries", "discovery", "discovery-outputs", "distribution-build",
        "client-projections", "archive-packaging", "archives")
SCOPES = (
    ("System context", "measured-skills", (
        ("maintainer", "measured-skills"), ("measured-skills", "client"), ("engineer", "client"))),
    ("Containers", "measured-skills", tuple(zip(PATH[:-1], PATH[1:], strict=True))),
    ("Components", "distribution-build", (
        ("dispatch", "catalog"), ("dispatch", "codex-copy"), ("dispatch", "claude-copy"))),
)


@cache
def blob(rev: str, path: str) -> bytes:
    return subprocess.check_output(["git", "show", f"{rev}:{path}"], cwd=ROOT)


def citation(rev: str, ref: str) -> str:
    match = re.fullmatch(r"([a-zA-Z0-9_./-]+)#L([1-9][0-9]*)-L([1-9][0-9]*)", ref)
    if not match or ".." in ref or ref.startswith("/"):
        raise ValueError(f"invalid source reference {ref}")
    path, start, end = match.groups()
    lines = blob(rev, path).decode().splitlines()
    if not int(start) <= int(end) <= len(lines):
        raise ValueError(f"invalid source range {ref}")
    return "\n".join(lines[int(start) - 1:int(end)])


def check_proof(rev: str, proof: Model) -> None:
    index, archive = blob(rev, INDEX), blob(rev, ZIP)
    with ZipFile(BytesIO(archive)) as packed:
        if (packed.namelist().count(MEMBER) != 1 or packed.getinfo(MEMBER).file_size != len(index)
                or not index == blob(rev, COPY) == packed.read(MEMBER)):
            raise ValueError("workflow index differs between the skill, plugin and ZIP")
    checksum = sha256(archive).hexdigest()
    if (proof["indexBytes"] != len(index) or proof["indexSha256"] != sha256(index).hexdigest()
            or proof["zipSha256"] != checksum or not proof["checksum"].startswith(SUMS + "#")
            or citation(rev, proof["checksum"]) != checksum + "  " + Path(ZIP).name):
        raise ValueError("stale archive proof")


def supports(ref: str, section: str, excerpt: str) -> bool:
    if not ref.partition("#")[0].endswith(".py"):
        return excerpt in section
    # Drop only the common margin of a whole source block. Stripping just
    # the first line can turn peers into a misleading nested statement.
    lines = section.splitlines()
    size = len(excerpt.splitlines())
    return any(dedent("\n".join(lines[i:i + size])) == excerpt for i in range(len(lines) - size + 1))


def check(model: Model) -> None:
    rev = model["revision"]
    if not re.fullmatch("[a-f0-9]{40}", rev):
        raise ValueError("pin a full commit")
    seen: set[str] = set()
    kinds = {"maintainer": "Person", "engineer": "Person", "measured-skills": "System",
             "client": "External system"}
    for view, (label, scope, pairs) in zip(model["views"], SCOPES, strict=True):
        if (view["label"], view["scope"]) != (label, scope):
            raise ValueError("wrong view or parent")
        for edge, pair in zip(view["edges"], pairs, strict=True):
            if (edge["from"], edge["to"]) != pair or edge["id"] in seen:
                raise ValueError(f"unexpected relationship {edge['id']}")
            seen.add(edge["id"])
            for key in pair:
                node = model["nodes"][key]
                kind = kinds.setdefault(key, label.removesuffix("s"))
                if node["kind"] != kind or (kind in {"Container", "Component"} and not node["tech"]):
                    raise ValueError(f"wrong type or missing technology for {key}")
                if not all(re.fullmatch(r"[A-Za-z0-9 .-]+", node[k]) for k in ("label", "role")) or not re.fullmatch(r"[A-Za-z ]*", node["tech"]):
                    raise ValueError(f"invalid node {key}")
            if not re.fullmatch(r"[a-z][a-z-]*", edge["id"]) or not re.fullmatch(r"[A-Za-z ]+", edge["verb"]) or not edge["detail"] or not edge["check"]:
                raise ValueError("incomplete relationship")
            records = [citation(rev, ref) for ref in edge["refs"]]
            if not records or not edge["excerpt"].strip() or not supports(edge["refs"][0], records[0], edge["excerpt"]):
                raise ValueError(f"check the evidence for {edge['id']}")
    if set(model["nodes"]) != set(kinds):
        raise ValueError("unmapped node")
    check_proof(rev, model["proof"])


def load() -> Model:
    data: Model = json.loads((DIR / "route.json").read_text(encoding="ascii"))
    check(data)
    return data


def affected(model: Model, changed: set[str]) -> list[str]:
    hits = [e["id"] for v in model["views"] for e in v["edges"]
            if any(r.partition("#")[0] in changed for r in e["refs"])]
    if changed & {INDEX, COPY, ZIP, SUMS}:
        hits.append("archive-proof")
    return hits


def markdown(model: Model) -> str:
    rev, nodes, proof = model["revision"], model["nodes"], model["proof"]
    url = f"{BASE}/blob/{rev}/"
    out = [
        "# How a route edit can reach a ZIP", "",
        "The chooser builds a guide inside a skill. The plugin builder copies that guide",
        "into the Claude tree. The ZIP builder reads the copy. Changing a route label",
        "can therefore change an archive even if no one edits the skill instructions.", "",
        f"[Source at {rev[:8]}]({BASE}/tree/{rev}) | [System context](#system-context) | "
        "[Containers](#containers) | [Components](#components) | [File comparison](#file-comparison)", "",
        "These C4 views follow one path through Measured Skills. Boxes name roles and",
        "technology. CLI means command-line program. Arrows read from source to target.",
        "Numbers identify the evidence rows in each view. Only the container view",
        "follows an ordered file path. None of the views records a running client.", "",
    ]
    for view in model["views"]:
        out += ["## " + view["label"], "", "**" + view["question"] + "** " + view["summary"], "",
                "Scope - " + nodes[view["scope"]]["label"] + ".", "", "```mermaid", "flowchart TD"]
        names: dict[str, str] = {}
        for edge in view["edges"]:
            for key in (edge["from"], edge["to"]):
                if key in names:
                    continue
                names[key] = "N" + str(len(names))
                node = nodes[key]
                tech = " / " + node["tech"] if node["tech"] else ""
                out.append(f'  {names[key]}["{node["label"]} ({node["kind"]}{tech}) - {node["role"]}"]')
        for n, e in enumerate(view["edges"], 1):
            out.append(f'  {names[e["from"]]} -->|"{n}. {e["verb"]}"| {names[e["to"]]}')
        out += ["```", "", "| Relationship | Evidence | Next check |", "| --- | --- | --- |"]
        for n, e in enumerate(view["edges"], 1):
            links = " ".join(f'[{ref.split("/")[-1]}]({url}{ref})' for ref in e["refs"])
            title = f'{nodes[e["from"]]["label"]} to {nodes[e["to"]]["label"]}'
            out.append(f'| {n}. {title} | {e["detail"]} {links} | {e["check"]} |')
        out.append("")
    out += ["## File comparison", "",
            f'The [generated index]({url}{INDEX}), the [Claude copy]({url}{COPY}) and',
            f'`{MEMBER}` in the [archive]({url}{ZIP})',
            f'contain the same {proof["indexBytes"]:,} bytes at this revision.', "",
            f'- Index SHA-256 `{proof["indexSha256"]}`',
            f'- [ZIP SHA-256]({url}{proof["checksum"]}) `{proof["zipSha256"]}`', "",
            "This checks the committed files. Upload, selection and use remain unverified.",
            "See [how to repeat the checks](README.md#check-the-walkthrough).", ""]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--markdown", action="store_true")
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--changes", action="store_true")
    args = parser.parse_args()
    model = load()
    if args.markdown:
        print(markdown(model), end="")
    elif args.changes:
        paths = subprocess.check_output(
            ["git", "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--name-only",
             "-z", model["revision"], "--"], cwd=ROOT)
        hits = affected(model, set(paths.decode(errors="replace").split("\0")))
        print("Recheck " + ", ".join(hits) if hits else "No tracked change to cited files or archive proof.")
    elif PAGE.read_bytes() != markdown(model).encode("ascii"):
        parser.error("walkthrough drift - inspect the model and regenerate Markdown")
    else:
        print("Checked three views, twelve relationships and the pinned archive. No client ran.")


if __name__ == "__main__":
    main()
