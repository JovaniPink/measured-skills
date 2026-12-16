# Contributing

Write skills in `skills/`. The `plugins/` folders are generated, so do not edit them by hand.

Before you start, read [the authoring guide](docs/authoring.md), [the security model](docs/security-model.md), and [the provenance policy](docs/provenance.md).

Then, for one skill at a time:

1. Add or update a single focused skill.
2. Record where its content came from in `provenance/catalog.json`.
3. Add test cases to `evals/cases.json`: three that should start the skill, three near misses that should not, and one safety case.
4. Regenerate the client packages and the Claude.ai archives with `python3 scripts/build_distributions.py` and `python3 scripts/package_claude_ai.py`. Git ignores `dist/`, so a new archive needs `git add -f`.
5. Run the checks listed in [the testing guide](docs/testing.md).
6. Keep observed results separate from assumptions in `docs/manual-smoke-tests.md`.

## Keep the release manifest current

The file `releases/<version>/manifest.json` records hashes of the generated packs, the Claude.ai archives, and some catalog files. After you change a skill, `python3 scripts/validate.py` reports `current checksum drift` until the manifest is refreshed. Refresh it in a second commit:

1. Commit the source change together with the regenerated `plugins/` and `dist/` folders.
2. On a clean checkout where HEAD is that commit, run `python3 scripts/build_release_manifest.py --source-commit <full 40-character commit hash>`.
3. Commit only `releases/<version>/manifest.json`.
4. Push both commits together. CI on the first commit alone fails by design.

Every file that changed after the last release needs its row in the current per-release ledger, `docs/audits/delta-ledger-after-0.19.0.json`. Its `before_sha256` comes from the release commit named in `release_baseline`; a new file has `null`. Run `python3 scripts/update_delta_ledger.py --sync --reason "..."` to record hashes, then extend the review text by hand when a row already has one. The ledger for the span ending at `v0.19.0`, `docs/audits/post-acceptance-delta-2026-10-20.json`, is closed: do not edit it. `python3 scripts/update_delta_ledger.py --check` and the unit tests fail when either rule is broken.

During a freeze, read [the release decision](docs/audits/release-decision-0.19.0.md#freeze) first. Changing a covered byte, other than a reviewed repin, ends the freeze and forces lifecycle and acceptance reruns.

Expected result: `python3 scripts/validate.py` ends with `All deterministic catalog validations passed.`

Merge the pull request with a merge commit. The check needs the source commit to stay in history, and a squash or rebase merge removes it.

The validator accepts ancestry through any parent; a source commit does not
need to appear on the first-parent chain. Repository settings may offer squash
and rebase even though this manifest contract requires a merge commit. Select
that method explicitly for each authorized pull request and verify the source
commit remains an ancestor afterward. The manifest verifies source ancestry and
artifact bytes; passing validation does not grant approval to merge.

## What a contribution must not contain

- secrets or credentials
- private system names or identifiers
- proprietary text
- absolute paths from your own machine
- claims about results we have not measured
- hooks, MCP servers, broad tool grants, or skill-level programs

The [glossary](docs/glossary.md) defines the terms used here. The [editorial style guide](docs/editorial-style.md) covers the writing rules.
