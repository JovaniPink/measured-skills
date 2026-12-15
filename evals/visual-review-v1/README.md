# Does a diagram help a reviewer reach the right conclusion?

A new direct write can bypass a required check. It cannot tell us whether a
quota was exceeded. Can a reader see both facts and find the lines that
support them? Can the [candidate](../../incubator/visual-review/visualize-code-change/SKILL.md)
produce a view that preserves that distinction?

These are two studies. Study 1 has not run. Study 2 ran its first wave on
December 15, 2026; see [the results](results-wave-1.md). This kit prepares synthetic
inputs offline. It collects no responses and grants no permission to run a
study, call a model, install a skill or publish results.

## Prepare one input

From the repository root, use the Python standard library.

```sh
python3 scripts/visual_review.py --check
python3 scripts/visual_review.py --case AC-05 --reader D
python3 scripts/visual_review.py --case AC-05 --assistant
python3 -m unittest discover -s tests -p test_visual_review.py
```

The reader command prints a standalone HTML page. To preview it, save that
output as a new local HTML file and open it offline. It uses native disclosure
controls and local anchors without scripts. The assistant command prints JSON
with the same files, map and question plus a fixed visualization request.

For a future authorized trial, supply only one output under a neutral name.
Keep the case key, condition, hashes, grading notes, repository and alternative
inputs out of the session. Readers can see the format. Blind graders to the
assignment where possible. Keep raw responses and timing records private.

## Inspect the claims before grading

[View rows](views.json) pair a phase and evidence type with a subject, verb,
object and source lines. The same rows supply the sentence and diagram.
Arrows read as labeled statements. Only call labels imply calls. An unknown
cites the limit of the supplied evidence. Observations refer to the synthetic
trace alone. Check the [explanation guide](../../docs/visual-explanations.md)
and [source fixtures](../architecture-continuity-v1/fixtures/snapshots.json).

| Cases | What a faithful view must preserve |
| --- | --- |
| AC-02 | Show registration through configuration. Delivery remains unknown. |
| AC-03 and AC-03/current | Both replace printer with archive. Only the first map conflicts with the new call. |
| AC-05 | Attribute the new direct write to the patch. W2 requires the service. No quota overrun was observed in the supplied evidence. |
| AC-06 | Separate S1's sole writer from the proposed second writer and pending approval. |
| AC-07 | A commit precedes the timeout and retry. Distinguish predicted row safety from a second acknowledgment. |
| AC-09 and AC-09/supplied | Only the second includes authority to confirm the field name. |
| AC-10 | Retain C8 and its Shelf edge across the rename. |
| AC-12 | Show both flag branches without choosing a production path. |

The [checker](../../scripts/visual_review.py) verifies the upstream pack, citation
coverage and each SHA-256 pin. Each pin uses the upstream digest function on
an object with `fixture` (the upstream case digest), `rows` and `request`
(the added request string). Review every changed line, label and direction
before updating a pin. A digest detects edits. It cannot establish meaning.
Have a second reviewer verify the table and [answer keys](../architecture-continuity-v1/oracles/expected.json)
against the files before scoring. Keep unresolved disagreements visible.

## Study 1. Reader comprehension

Randomize readers across A (text), B (text and a static diagram), C (B with
collapsible relationships) and D (C with expandable line links). Use the
same underlying statements, records, viewport and task limits. Counterbalance
case order. Give each reader only one version of a case family. The two
controls change one input each. Count eight independent base cases.

Record the conclusion, cited lines, confidence from 0 to 100 and elapsed
time before feedback. Score the affected components, directed edges, change
attribution, supported impact, missing evidence and next check separately.
Compare time to correct answers, wrong answers, timeouts and verification
effort by arm. Report confidence on wrong answers and the count of confident
errors using a cutoff registered before comparison. Investigate any increase
even if the average task is faster. These synthetic cases cannot establish
performance on real reviews or identification of pre-existing defects.

## Study 2. Incremental skill value

Count three comparison families with both endpoints. Use AC-03 (including
its current-map control), AC-05 and AC-10. In fresh sessions, hold the
assistant packet and shared guide constant. Compare a request alone, the
request with the nearest existing skill, and the request with the draft
instead. Use `review-code-change` for AC-05 and `explain-codebase` for AC-03
and AC-10. Score AC-02, AC-06, AC-07, AC-09 (both inputs) and AC-12
separately as routing or missing-endpoint probes. A single trace cannot
support change attribution.

Freeze model, effort, rendering requirements, permissions and budget.
Record the loaded instruction bytes, activation gaps, tokens and elapsed time.

Score each material arrow and its text equivalent against the same claims.
Check direction, phase, stable identity, uncertainty and line support.
Count omissions, unsupported additions, invented approvals, false runtime
claims and diagram-to-text conflicts separately. Inspect output as inert data.
Follow the [candidate review plan](../../incubator/visual-review/README.md)
and [evaluation guidance](../AGENTS.md). Calibrate graders on a separate
pilot, register margins and stop rules before comparison, and retain the
shared guide if the candidate adds no material value.

## Study 2 registration

Study 2 was registered before any run. The [study record](study.json) pins
the frozen text, each packet's SHA-256, the arms, families, probes and the
calibration pilot. The [scoring rubric](rubric.md) holds the gate, the error
counts and the stop rules. Both were committed before any run.

Every arm gets the same packet and the same shared guide: the method
sections that the draft's reference repeats word for word. The guide's
worked examples answer study cases, so no arm sees them. A skill arm's
prompt adds one first sentence that asks for the Skill tool by skill name.

The first pilot, on December 15, loaded skills with a slash command. The
plugin eval runner sends a case prompt as written, so neither skill loaded,
and it deleted each run's trace at exit, so no answer survived. That pilot
is not graded. The runner now names the Skill tool and keeps every run's
sandbox and full result.

[arms.json](arms.json) proposes one envelope for Claude Code: client,
model, effort and withheld tools. Ceilings are hard stops for one pass.
Each arm needs the maintainer's own yes, and so does any change to the
envelope.

| Arm | Cases | Runs each | Ceiling |
| --- | --- | --- | --- |
| `visual-pilot` | 3: AC-08 in each arm, outside the comparison | 1 | $2.00 |
| `visual-wave-1` | 18: 12 matched cells and 6 probes with the draft | 1 | $10.00 |

Export an arm from a clean commit to a new folder outside the checkout.
The exporter refuses to run if the frozen text or a packet has changed. It
runs no client.

```sh
python3 scripts/export_plugin_evals.py --suite evals/visual-review-v1 --arm visual-pilot --output /private/tmp/measured-visual-pilot
```

Keep raw answers and traces in the private evidence folder. Commit only
aggregate scores and the gate result.

### Antigravity wave and graders

The maintainer also ran the same 21 cells in Antigravity CLI 1.5.24 with
Gemini 4 Neon. Each cell ran in a workspace holding only its arm's skill,
and a skill arm's prompt opened with the skill's slash command. The study
record's `client_runs` lists that envelope and its load checks. That wave is
evidence for that client only. It does not join the Claude Code gate.

The maintainer did not grade. Each wave therefore has two model graders,
each from a harness other than the one under test. Codex grades both waves.
Antigravity grades the Claude Code wave, and Claude Code grades the
Antigravity wave. The study record's `graders` entry holds this assignment,
how new graders calibrate on the pilot, and how disagreements settle. It was
recorded before any grader 1 score existed.

### Wave 1 result

The [Wave 1 results](results-wave-1.md) hold the aggregate counts. On Claude
Code the registered gate did not pass: the draft tied the request alone at
two critical errors. Under the rubric, the shared guide stays alone. Two
probe findings on the draft must be addressed before any promotion. On
December 15, 2026, the maintainer ruled that 0.20 ships the shared guide only.
An outside review then found that the settlement rule as run was broader than
the registered wording; under the registered wording the gate would pass. The
maintainer ruled that the rule as run governs, and the results show both.
