# Review a change against the map

## Can the two architecture drafts change a client package?

For [PR 109](https://github.com/JovaniPink/measured-skills/pull/109), the
answer at the inspected revisions is **no change to the tracked packages**.
The proposal stays in documentation and the incubator. The same conclusion
would need fresh evidence if a draft moved into the canonical inventory.

The comparison is from `8f13c329e2f36e4fa8270d1803cee1b6daa13f1f`
to `e27b4dece1a00a5902ca4ba8f765c75e95c277d3`. It excludes later work.
Use the [source register](evidence.md) to check the reasoning.

| Question | Evidence and finding |
| --- | --- |
| Does the inventory change? | Four documentation paths and seven incubator paths changed. Both drafts are Markdown outside the enumerated directories. The 91 canonical entry points and four packs are unchanged (MS-01, MS-02). |
| Do generated copies or release bytes change? | No changed path matches a file or falls inside a tree in the 124-entry manifest. No generator or registry changed. This clears the direct artifact concern for the inspected diff (P2, MS-07). |
| Is the proposal accounted for? | The diff omits the changed-file record required by P3. Its earlier baseline also lacks the two workflow hash updates from the Python version change. Reconcile the records against the reviewed files before relying on the inventory test. |
| Did the hosted checks reach the tests? | The [December 4 job](https://github.com/JovaniPink/measured-skills/actions/runs/47420875308/job/145348763436) checked out the pull request merge revision. Python 3.15.2 selected a wheel for `librt==0.15.0` whose hash differed from the lock. Installation stopped before validation and tests. The testing guide describes Python 3.12. Keep the lock intact while investigating the mismatch. |
| What is still unknown? | No evidence here establishes candidate activation, client outcomes, a working guard or approval to promote either draft. |

**Advisory disposition.** Proceed with documentation review. Hold a merge
recommendation pending the audit reconciliation and applicable checks.
A path comparison cannot establish that a test passed or a release was
approved. Recheck both sides when the base moves.

To repeat the path check with both commits available, run this read-only
example from the repository root.

```sh
python3 - <<'PY'
import json, subprocess
base = "8f13c329e2f36e4fa8270d1803cee1b6daa13f1f"
head = "e27b4dece1a00a5902ca4ba8f765c75e95c277d3"
def git(*args):
    return subprocess.check_output(["git", *args], text=True)
paths = git("diff", "--no-renames", "--name-only", base, head).splitlines()
items = json.loads(git("show", base + ":releases/0.19.0/manifest.json"))["artifacts"]
hits = {p for p in paths for item in items
        if p == item["path"] or p.startswith(item["path"].rstrip("/") + "/")}
print(len(paths), "paths,", len(items), "entries, overlap", sorted(hits))
PY
```

## What should survive a change of format?

Use the [Markdown model](README.md) as a baseline. Keep the original
authorities in place. A diagram answers a scoped question. It does not
carry all the evidence needed to reproduce this review.

For a separately approved trial, encode the same model in linked Markdown
records and in a structured architecture workspace. Pin the specification,
reader, writer and export versions separately. Distinguish editable source
from generated interchange files. Compare a read, export and fresh import
against these original records using identical inputs.

| Test edit on a disposable copy | Required observation after the round trip |
| --- | --- |
| Rename the archive step | Retain `archive-packaging`, its parent, the incoming Claude dependency and the outgoing archive edge. |
| Change only the generated index | Flag the discrepancy with the pinned inputs. Keep the authoring exception and P2 in force. |
| Propose another client | Preserve proposed status, unknown owner, consumers, contract version and missing approval. Do not add it to the current package view. |
| Remove an evidence line or a relationship | Identify the missing claim, affected view and exact source. Silent loss fails the trial. |
| Supply conflicting discovery output | Preserve the human decision and conflicting observation separately. Refresh dependent summaries and keep unrelated IDs stable. |

Compare direction, authority, dates, source hashes, limitations and scoped
views by meaning. Record any information that requires a companion file and
the minutes needed to reconcile it. Keep plain records if a conversion loses
a material claim, invents approval or costs more to maintain than it saves.
No converter, external service or executable model was used in this example.
