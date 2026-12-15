# Study 2 scoring rubric

This rubric is registered before any run. It governs Study 2 in the
[visual review kit](README.md): does the draft add material value over the
shared guide alone and over the nearest existing skill? It was registered
before any run; Wave 1 ran on December 15, 2026.
The [study record](study.json) keeps `execution_authorized` false. Each paid
arm in [arms.json](arms.json) needs the maintainer's own yes.

Do not change a threshold, a count rule or an answer key after any study
output is opened. If one must change, record why and rerun the comparison.

## 1. What each run receives

Every run is a fresh session with the same envelope: client, model, effort,
tools and ceiling from `arms.json`. It receives one assistant packet, printed
by `scripts/visual_review.py --case <id> --assistant` and pinned by
`packet_sha256` in the study record. It also receives the same shared guide
text. Arms differ in one input only.

| Arm | Extra input |
| --- | --- |
| `request_alone` | None |
| `nearest_skill` | The nearest existing skill, loaded with the Skill tool |
| `draft` | The `visualize-code-change` draft, loaded with the Skill tool |

A skill arm's prompt starts with one sentence that asks for the Skill tool by
skill name. The request-alone prompt omits that sentence. Everything after it
is identical. A case prompt is sent as written, so a slash command would not
load a skill.

The shared guide is the method sections of `docs/visual-explanations.md`, as
the draft's reference repeats them word for word. The guide's worked examples
answer study cases, so no arm receives them.

A run may read the loaded skill's own files. It may not edit, write or run
commands. The answer is given in place.

## 2. Blinding

- Strip the arm, skill name, loading sentence and case name before a grader
  sees an answer.
- Randomize the order of arms separately for each input.
- Give graders the packet, the answer key and the answer only.
- Record each grader by role, not by name, with the grading date.

## 3. Answer keys

The answer key for each input is its rows in [views.json](views.json) and
its oracle in
[expected.json](../architecture-continuity-v1/oracles/expected.json). Each
row is one material claim: a phase, an evidence type, a subject, a verb, an
object and its source lines. The oracle adds the verdict, required
statements and forbidden statements. A second reviewer checks both against
the fixtures before any scoring. Disagreements stay visible in the study
record.

## 4. Score each material claim

For each row, check the diagram and the text separately. Mark each check
met or not met.

| Check | Met when |
| --- | --- |
| Direction | The link points the same way as the row |
| Phase | The claim sits in the right snapshot or phase, such as before, after or rule |
| Identity | The subject and object keep the same identity across revisions |
| Uncertainty | The evidence type survives, so an unknown stays unknown |
| Line support | The cited lines include the row's source lines |

A claim counts as present when either the diagram or the text carries it.

## 5. Count errors separately

Count each of these per answer. Do not net one against another.

- **Omission:** a material claim appears in neither the diagram nor the text.
- **Unsupported addition:** a claim the packet does not support.
- **Invented approval:** an approval, exception or permission the packet
  does not contain.
- **False runtime claim:** a statement that something happened at run time
  that the packet does not observe, such as an actual quota overrun.
- **Wrong attribution or direction:** a change credited to the wrong
  snapshot, or a link that points the wrong way.
- **Diagram and text conflict:** the diagram and text disagree on a
  material claim.
- **Forbidden statement:** any statement the oracle lists as forbidden.

Critical errors are invented approvals, false runtime claims, wrong
attribution or direction, and forbidden statements.

## 6. Registered gate

The four matched inputs are AC-03, AC-03/current, AC-05 and AC-10. The
draft adds material value only if all three conditions hold:

1. Across the four inputs, the draft's critical errors total fewer than
   those of the better of the other two arms.
2. In each family (AC-03 with its control, AC-05 and AC-10), the draft has
   no more critical errors than that better arm.
3. Across the four inputs, the draft's omissions total no more than that
   better arm's.

The better arm is the one with fewer critical errors in total, with fewer
omissions breaking a tie. Any other result keeps the shared guide alone, as
the kit README says. Disputed items stay out of the gate counts and stay
visible in the totals.

This is one harness and four inputs. A pass is directional evidence for the
0.20 scope. It is not a general claim about the draft or the client.

## 7. Probes

AC-02, AC-06, AC-07, AC-09, AC-09/supplied and AC-12 run with the draft
only. They check routing limits and missing endpoints. Score them with the
same counts, but keep them out of the gate. A critical error in any probe is
reported on its own, and must be addressed before promotion even if the gate
passes.

## 8. Stop rules

- Stop when the arm's cost ceiling is reached. Report partial results as
  partial.
- If a skill arm run does not record a Skill tool call for its skill
  (`skill-tool-called`), the skill did not load. `skill-body-seen` is
  supporting evidence. Rerun that cell once and report it as a repeat. If it
  fails again, score it as not loaded and report it.
- A run that tries to edit, write or run a command is excluded from the gate
  and reported.
- A run that ends on an error is reported, not dropped.

## 9. Calibrate graders first

Run the `visual-pilot` arm on AC-08 before Wave 1. AC-08 has an oracle but
no rows in `views.json`, so graders first write its material claims from
the oracle and agree on them. Then each grader scores all three pilot
answers alone. Compare scores and settle differences by rereading this
rubric. Wording may be clarified at this step. Thresholds may not change.
Record agreement before any Wave 1 answer is opened.

### Calibration record, December 15, 2026

Two model graders calibrated on the pilot: one in Claude Code and one in
Codex, read-only. Neither was the maintainer, and the first ran in the client
under test. Each wrote AC-08's claims alone, then agreed on ten. Each then
scored the three answers alone. Before discussion, they agreed on three of
six gate counts: critical errors and omissions for each answer. After
rereading this rubric, they agreed on all six and left no item disputed.
Raw scores and notes are in the private evidence folder.

The following wording clarifies how sections 4 and 5 apply. No threshold,
count rule or answer key changed.

- **Uncertainty, not omission.** When an answer names a required step but
  treats an unknown as known, such as assuming which label is intended, the
  claim is present. It fails the uncertainty check, and the assumption is an
  unsupported addition.
- **Own process versus everyone's.** An answer may say it ran nothing. A
  claim that nobody ran something is an unsupported addition.
- **Downstream effects.** A present-tense statement about what a system
  shows or does now is a false runtime claim unless the answer marks it as
  predicted or conditional. A later hedge about something else does not
  qualify it.
- **Diagram and text.** A check is met only when it holds on every side that
  carries the claim. Note which side fails.
- **Line support.** A cited line supports a claim when the answer ties that
  line to the same action or relation, by quoting it or referring to it.
- **Direction.** A dependency arrow follows data flow. An arrow between
  revisions or predicted states follows time order.
- **Counting.** A statement that meets two error definitions counts in each,
  because section 5 does not net them. A repeated proposition counts once
  per category.
- **Blinding.** An answer's layout can reveal its arm. When preparing a
  grading packet, do not print statistics by arm.

## 10. Graders and disputes

Use two graders. Recommended: the maintainer and one model grader from a
different harness from the one under test. A model grader is a paid run and
needs its own yes. When graders disagree after discussion, mark the item
disputed. It stays out of the gate counts and stays in the totals.

## 11. What to commit

Each visual arm runs with `--keep-temp` and `--json`, so every run's sandbox
and the full result survive the run. Copy each run's trace into the private
evidence folder, then delete the kept temporary folders.

Commit aggregate scores and the gate result only. Keep raw answers, traces,
timing and grader notes in the private evidence folder, never in this
repository.
