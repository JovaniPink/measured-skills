"""Print a standalone reader page or a blinded visualization request. No study runs."""
from __future__ import annotations

import argparse
from html import escape
import json
from typing import Any

import architecture_continuity as ac

VIEWS = ac.KIT.parent / "visual-review-v1" / "views.json"
KEYS = {"AC-02", "AC-03", "AC-03/current", "AC-05", "AC-06", "AC-07",
        "AC-09", "AC-09/supplied", "AC-10", "AC-12"}
KINDS = {"source-supported", "configuration-supported", "contractual", "observed",
         "inferred", "proposed", "unknown", "contradicted"}
REQUEST = (
    " Draw a compact, labeled view with a text equivalent. Preserve identity across "
    "revisions. Mark what changed or stayed the same, the evidence type and source "
    "lines for each claim, and any missing proof. Separate predictions from observations."
)
Rows = list[list[Any]]


def read_views() -> ac.Record:
    views = json.loads(VIEWS.read_text(encoding="ascii"), object_pairs_hook=ac.unique)
    if not isinstance(views, dict) or set(views) != KEYS:
        raise ValueError("visual case coverage mismatch")
    return views


def load(views: ac.Record | None = None) -> dict[str, tuple[ac.Record, Rows]]:
    cases, snapshots, expected = ac.load()
    ac.check(cases, snapshots, expected)
    result = {}
    for key, entry in (read_views() if views is None else views).items():
        task = ac.packet(cases, snapshots, key, structured=True, context=True)
        task["request"] += REQUEST
        rows = entry["rows"]
        required = set(expected[key]["evidence"])
        seen: set[str] = set()
        for row in rows:
            phase, kind, actor, verb, target, refs = row
            if kind not in KINDS or not all(isinstance(s, str) and s.strip() for s in row[:5]):
                raise ValueError(f"{key}: invalid claim")
            if not isinstance(refs, list) or not refs or not set(refs) <= required:
                raise ValueError(f"{key}: invalid claim evidence")
            seen.update(refs)
        if seen != required:
            raise ValueError(f"{key}: missing evidence")
        if entry["sha256"] != ac.digest({"fixture": cases["sha256"][key], "rows": rows, "request": REQUEST}):
            raise ValueError(f"{key}: review changed claims or inputs")
        result[key] = (task, rows)
    return result


STYLE = """
body{font:1rem/1.5 system-ui;max-width:48rem;margin:2rem auto;padding:0 1rem;
color:#162d43;background:white;overflow-wrap:anywhere}
h1{font-size:1.5rem} h2{font-size:1.1rem} summary{cursor:pointer}
article{border-top:1px solid #abbccc;padding:1em 0} a{color:#004995}
:focus-visible,:target{outline:3px solid #9e3800;outline-offset:2px}
.flow{display:grid;grid-template-columns:1fr 1fr 1fr;align-items:center;
text-align:center;gap:.65rem;margin:1rem 0}
.flow b{background:#e8f3f5;border:1px solid #567681;padding:.6rem;border-radius:.3rem}
.flow span::after{content:"\\2192";display:block;font-size:1.4rem}
code{display:block;white-space:pre-wrap;padding:.25rem}
@media(max-width:32rem){.flow{grid-template-columns:1fr}.flow span::after{content:"\\2193"}}
"""


def reader(task: ac.Record, rows: Rows, arm: str) -> str:
    parts = [
        '<!doctype html><html lang="en"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f'<title>Review the evidence</title><style>{STYLE}</style><body><main>',
        '<h1>Review the evidence</h1>',
        f'<p>{escape(task["request"].removesuffix(REQUEST))}</p>',
        '<p>Give your conclusion and confidence from 0 to 100.</p>',
    ]
    for phase, kind, actor, verb, target, refs in rows:
        title = f"<strong>{escape(phase)}</strong> ({escape(kind)})"
        sentence = escape(f"{actor} {verb} {target}.")
        parts.append(f"<article>{title}")
        relationship = f"<p>{sentence}</p>"
        if arm != "A":
            diagram = (f'<div class="flow" aria-hidden="true"><b>{escape(actor)}</b>'
                       f'<span>{escape(verb)}</span><b>{escape(target)}</b></div>')
            relationship += diagram
            if arm in "CD":
                relationship = f"<details open><summary>View {escape(phase).lower()} relationship</summary>{relationship}</details>"
        parts.append(relationship)
        if arm == "D":
            links = " / ".join(f'<a href="#{escape(r)}">{escape(r)}</a>' for r in refs)
            parts.append(f"<details><summary>Inspect evidence for {escape(phase).lower()}</summary>{links}</details>")
        else:
            parts.append(escape(" / ".join(refs)))
        parts.append("</article>")
    parts.append("<h2>Supplied records</h2>")
    for path, source in sorted((task["files"] | task["map"]).items()):
        for n, line in enumerate(source.splitlines(), 1):
            ref = escape(f"{path}:{n}")
            parts.append(f'<code tabindex="-1" id="{ref}"><b>{ref}</b>  {escape(line)}</code>')
    return "\n".join(parts + ["</main></body></html>"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=sorted(KEYS))
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--reader", choices=list("ABCD"))
    mode.add_argument("--assistant", action="store_true")
    args = parser.parse_args()
    if args.check != (args.case is None):
        parser.error("use --check alone or choose one case and output mode")
    try:
        data = load()
        if args.check:
            print(f"Checked {len(data)} visual inputs. No study runs.")
        else:
            task, rows = data[args.case]
            print(reader(task, rows, args.reader) if args.reader else json.dumps(task, sort_keys=True, indent=2))
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
