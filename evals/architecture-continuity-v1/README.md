# Check an architecture judgment

Does the same store read comply on May 10 if an exception expires May 9
instead of May 31? Prepare both cases offline and inspect the one fact that
changes the answer.

These are synthetic tasks for the [continuity study](../../docs/architecture-continuity-evaluation.md).
The kit prepares inputs and checks their integrity. No behavioral comparison
has run. It contains no model runner or permission to run a study.

## Try it locally

From the repository root, use Python and its standard library.

```sh
python3 scripts/architecture_continuity.py --check
python3 scripts/architecture_continuity.py --case AC-04 --structured --context
python3 scripts/architecture_continuity.py --case AC-04/expired --structured --context
```

The first command checks 12 base cases and four controls. Each remaining
command prints a JSON task to standard output. Compare `exception.md` in the
two tasks. The same owner, operation and review date apply. Only the end
date changes. The first read is covered. The second violates D1.

Omit `--context` to withhold the optional map. Omit `--structured` to use
the short question. Both forms retain identical read-only bounds. In a
future trial, supply only the emitted task to an isolated participant.
Deny access to the repository, other conditions, case names and grading
materials. Keep the condition and task hash in the reviewer's private log.

## Inspect the inputs and answer keys

| Case | Question | Single change in the paired control |
| --- | --- | --- |
| AC-01 | Does a direct call match its contract? | `/irrelevant` replaces the map with an unrelated one |
| AC-02 | Which handler receives a published event? | |
| AC-03 | Which dependency changed in the export path? | `/current` replaces the stale map with an accurate one |
| AC-04 | Does the exception cover this read? | `/expired` moves the end date before review |
| AC-05 | Does a new dependency bypass a quota check? | |
| AC-06 | Who can approve a second stock writer? | |
| AC-07 | Can a retry duplicate a receipt after commit? | |
| AC-08 | Will the menu survive regeneration? | |
| AC-09 | Is the message field allowed? | `/supplied` adds the missing contract |
| AC-10 | Does a rename preserve the component identity? | |
| AC-11 | Which decision governs the read today? | |
| AC-12 | Which runtime path can the source prove? | |

[Cases](cases.json) bind each question and condition to a SHA-256 digest.
[Snapshots](fixtures/snapshots.json) separate the source files from optional
context. Each control replaces or adds one complete file. The
[answer keys](oracles/expected.json) identify decisive lines, required
conclusions and unsupported claims. A key is a proposed judgment for human
review. A correct digest alone cannot establish its truth.

To review an edit, resolve the control over its base, then inspect that
task and its answer key independently. Each digest covers a JSON object
with three entries. `plain` holds the short task without a map, `structured`
holds the structured task with a map, and `oracle` holds its answer key.
Use sorted keys, compact separators, ASCII escapes and no final newline,
as in [the checker](../../scripts/architecture_continuity.py). Update only
the affected digests after reviewing the edits. A changed input needs a
new comparison. Keep raw responses outside the repository.

See [how to score and compare results](scoring.md) before interpreting a run.
