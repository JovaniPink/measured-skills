# Review comparison v2

This [study](study.json) is `prepared_not_run`. Execution remains unauthorized
(`execution_authorized: false`). The [December 29 pilot](../review-comparison-v1/pilot-2026-12-29.md)
and its [scores](../review-comparison-v1/pilot-2026-12-29.csv) belong only to v1.
The eight synthetic cases are reused here, so they provide no new held-out evidence.

V2 keeps the [three requests](study.json), case IDs, requirements, head files,
answer keys and [grading rules](../review-comparison-v1/rubric.md). Use
`structured_request` as the reference for `structured_plus_skills`.

## What changed

| Cases | Patch correction |
| --- | --- |
| rc-01, rc-02, rc-06, rc-07, rc-08 | Match the hunk ranges and context to the supplied functions. |
| rc-04 | Correct the verifier hunk and show the new six-line test as a file added from `/dev/null`. |
| rc-05 | Count all six consumer lines on each side. Git accepted the five-line header in v1. |
| rc-03 | Keep the original diff and workspace hash. |

Each case records the old contents of changed paths in `base_files`, reconstructed
from the original removals, context and head files. A null value means the file
was absent. Other paths stay the same. The case hash covers the full case
file, including `base_files`, the answer key and the grading notes.
The workspace hash covers only the case ID, requirement, diff and head files.
Materialization excludes the old files, answer key and grading notes.

## Offline checks

Run these commands from the repository root with Python and Git available.

```sh
python3 scripts/review_comparison.py --kit v2 --check
python3 -m unittest discover -s tests -p test_review_comparison.py
work=$(mktemp -d)
python3 scripts/review_comparison.py --kit v2 --materialize rc-05-mixed-version-rollout "$work/view"
git -C "$work/view" apply --reverse --check CHANGE.diff
```

The checker counts old and new lines independently and matches them at the
declared positions. It runs `git apply --check` against the base and
`git apply --reverse --check` against the head in temporary directories.
The tests also reverse each materialized patch, compare the entire base tree,
apply it forward and compare every restored byte.

Each version has a pinned manifest hash in the checker. This protects the
prompts, case list and recorded hashes even if someone edits a patch and its
old file together and recalculates the hashes. A regression test separately
reconstructs each old file from the displayed v1 lines. Use a new version
for a changed comparison.

Materialization, receipt checks and summaries verify the selected kit first.
The packet check rejects file names that would overwrite the requirement or
diff. Git checks use temporary files and ignore local repository settings.

Omitting `--kit` selects v1, including its historical hash-only patch checks.
Use `--kit v2` for v2 receipt linting and summaries as well. Keep the two
study IDs separate even for rc-03. No command above runs a review.
