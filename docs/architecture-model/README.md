# How a skill reaches a client

[Follow a route edit into a ZIP](walkthrough.md). Start with the people
and systems, follow the files through the build, then open the plugin
builder to see which code selects each client. The links point to the
same revision as this model.

A request to fix a skill in a plugin should start upstream. First check the
canonical instructions, then the rules that produce that client's copy.
One reference inside the canonical tree also comes from a generator. Editing
that file by hand can leave every copy out of sync.

This map traces authoring through packaging in Measured Skills 0.19.0 at
`8f13c329e2f36e4fa8270d1803cee1b6daa13f1f`. It is a proposed reference
model for review. The [evidence register](evidence.md) ties each step to
source and records what remains unknown. The [continuity proposal](../architecture-continuity-proposal.md)
defines the terms used here. See the [worked review](review.md) to check
the two proposed skills against the map and plan a format conversion test.

## Who uses what

Maintainers author and check a portable library with repository scripts.
Engineers can copy a request from a guide or select a packaged workflow in
a supported client. Each client controls installation, invocation and tool
access. The repository contains files and build steps. This view makes no
assumption about separately deployed services.

The stable parent ID is `measured-skills`. The table keeps the original
prototype IDs as the view expands. The maintainer decides release scope.
Individual component owners remain unverified.

| Element ID | Kind and responsibility | Source of authority |
| --- | --- | --- |
| canonical-source | Authored files under `skills/` | Instructions, references and invocation metadata, with the index exception below |
| registries | Maintained records | `catalog/skills.json` classifies skills, `catalog/workflows.json` defines routes, `catalog/revocations.json` lists exclusions, and `provenance/catalog.json` records origins |
| discovery | Generator | Combines committed inputs and checks their revision |
| discovery-outputs | Generated files | `dist/discovery/`, the reader guide and the bundled workflow index |
| distribution-build | Generator | Applies pack membership and each client's copy rules |
| client-projections | Generated files | Client trees in `plugins/` and corresponding marketplace files |
| archive-packaging | Generator | Packages one Claude projection per active skill |
| archives | Generated files | ZIP files and their checksum list in `dist/claude-ai/` |
| verification | Checks | Rebuilds projections for comparison and checks catalog consistency |
| release-evidence | Records | Manifest for byte identity, dated lifecycle records for client observations |

## Which outputs depend on the change

Arrows show data flow. The checks and release decision have separate
entry points. The diagram does not imply automatic execution.

```mermaid
flowchart TD
  S["canonical-source"] -->|instructions and metadata| D["discovery"]
  R["registries"] -->|taxonomy and routes| D
  D -->|generates| I["discovery-outputs"]
  I -->|bundled index only| B["distribution-build"]
  R -->|revocations| B
  S -->|skill files| B
  B -->|client rules| P["client-projections"]
  P -->|Claude skill files| Z["archive-packaging"]
  S -->|active names and pack| Z
  Z -->|writes| A["archives"]
```

The generated index is `skills/choose-workflow/references/workflow-index.md`.
Discovery excludes this output from its own input hashes. The distribution
builder copies it with the skill. A route edit can therefore change plugin
and archive bytes even if no authored skill text changes. Check the index
before rebuilding those copies (MS-04, MS-02, MS-03).

## Trace a proposed addition

Suppose a maintainer wants to promote an explicit-only draft. The following
is a predicted path through the source. No promotion or build is authorized
by this example.

1. **Check the decision first.** A draft in `incubator/` stays outside
   the skill inventory. A new directory under `skills/` changes enumeration.
   Stop at the proposal while the affected release bytes are frozen. Identify
   the intended release and required reviews before moving the draft (P1, P2).
2. **Prepare the inputs for an authorized future candidate.** Add the skill's
   metadata, provenance, taxonomy and routing tests. Check whether the
   workflow registry needs a new route. Verify revocation and pack membership
   separately (MS-01, MS-08).
3. **Pin discovery.** Commit the inputs. Generate against that commit and
   check the exports. If an input differs, reconcile it with the pinned
   revision before rebuilding downstream copies (MS-04).
4. **Generate client copies.** Expect a namespaced Codex prompt, a Claude
   copy with explicit invocation control and no Antigravity copy of this
   skill. An unexpected omission needs a check against the actual invocation
   policy (MS-02).
5. **Package and check.** A missing Claude input can interrupt packaging
   after old archives have been removed. Restore the intended projection,
   rebuild the complete set and check it before relying on any ZIP (MS-03).
   Compare regenerated trees and marketplaces, then inspect any drift at
   its source (MS-05).
6. **Record identity and qualify separately.** For a new release inventory,
   commit the inputs and generated artifacts, build the manifest from that
   clean commit, then commit the manifest separately. Run the full checks
   and unit tests. Retain the source ancestry. Require fresh evidence for
   changed client packages and a separate release decision (MS-06 to MS-08,
   P2, P3).

If the candidate is withdrawn, keep the draft outside the catalog. For
changes already committed on a candidate branch, revert the affected change
set together and recheck against the prior inventory before reusing evidence.

## Check the walkthrough

The [reviewed route](route.json) narrows these records to a single
question. A container here means a runnable program or a local file store.
The workflow index and Claude copy stand for the relevant parts of
`discovery-outputs` and `client-projections`. The component view covers
helpers inside `distribution-build`. Code excerpts provide the final
detail. See [C4 diagram scope](https://c4model.com/diagrams) and
[notation](https://c4model.com/diagrams/notation).

From a checkout with the pinned commit in its history, run the following
commands. They use Python and local Git. They read files without starting
a client or extracting the ZIP to disk.

```sh
python3 scripts/architecture_walk.py --check
python3 scripts/architecture_walk.py --changes
```

The first command checks the directed paths, source ranges, excerpts,
archive contents and generated Markdown. The second names relationships
to revisit when a cited file differs between the pin and the tracked
working tree. It checks entire files. An unrelated line can trigger a
review. It cannot detect new consumers, untracked files or a missing
citation. A changed file alone cannot establish a removed relationship.

When the source moves, inspect both revisions. Keep IDs where the
responsibility survives. Update the pin, claims, excerpts and proof in
`route.json` together. Review any topology change in the script and tests.
Regenerate the page with `python3 scripts/architecture_walk.py --markdown`
and save that output as `docs/architecture-model/walkthrough.md`. Review
the diff and repeat the checks. A site can consume a reviewed copy of
the same JSON. Pin it separately and keep the source revision visible.
