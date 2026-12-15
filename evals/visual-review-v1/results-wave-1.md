# Study 2, Wave 1 results

Recorded December 15, 2026, after both graders settled and before any
ruling on scope. This file holds aggregate counts and the gate result only.
Raw answers, traces, quotes and grader notes stay in the private evidence
folder ([rubric](rubric.md) section 11).

## Outcome

On Claude Code, the gate does not pass. The draft did not have fewer
critical errors than the better of the other two arms: both had 2. This uses
the settlement rule as run, which the maintainer ruled governs. Under the
registered wording it would have passed; see
[Settlement rule: registered and as run](#settlement-rule-registered-and-as-run).

Two probe findings stand on their own, whatever the gate says. The draft
made one false runtime claim on AC-07 and left one omission on AC-12. Both
must be addressed before any promotion (section 7).

The Antigravity wave is reported separately below. It is not part of the
gate.

**Ruling.** On December 15, 2026, the maintainer ruled that 0.20 ships the
shared guide only and `visualize-code-change` stays in the incubator. That
ruling came before an outside review found the settlement-rule difference
below. The ruling does not depend on it: the AC-07 critical error blocks
promotion under either reading (section 7). On the same day the maintainer
ruled that the settlement rule as run governs the recorded result.

## Settlement rule: registered and as run

The rule recorded before grading (`graders.settlement` in the
[study record](study.json)) says each grader "keeps or withdraws each of its
own" instances, and an instance both graders hold counts. The settlement
prompt that was run also let each grader accept or reject the other's
instances. That matches how the AC-08 pilot was settled, but the registered
text did not say it, and the change was not recorded before settlement.

The difference decides the Claude Code gate. On AC-03, grader 2 cited two
false runtime claims in every arm's answer. Grader 1 had cited one of them,
as a single combined claim, in two arms and none in the draft. At settlement,
grader 1 accepted all six.

| Critical errors, matched inputs | `draft` | `request_alone` | `nearest_skill` | Gate |
| --- | ---: | ---: | ---: | --- |
| As run: accepting the other grader's instances | 2 | 2 | 3 | Not passed |
| As registered: only instances both graders cited | 0 | 1 | 1 | Passed |

Under the registered reading, all three conditions hold: 0 is fewer than 1,
no family is worse and omissions are equal. The draft's two AC-03 sentences
make the same kind of claim as the other arms' sentences; the registered
reading scores them differently only because grader 1 did not cite them in
its first pass. The Antigravity wave and the probe findings are the same
under both readings.

**Ruling on the rule.** The maintainer ruled that the rule as run governs:
it scores the same claim the same way in every arm and matches how the AC-08
pilot was settled. The registered text was not updated before settlement,
and this file keeps both readings so that gap stays visible.

## What ran

| Client | Model | Cells | Load checks |
| --- | --- | --- | --- |
| Claude Code 2.1.337 | `claude-sonnet-5-5`, medium effort | 18 study cells for $0.77 of the $10.00 ceiling, after a 3-cell pilot | Every skill-arm cell called the Skill tool for its own skill; no run wrote or ran a command |
| Antigravity CLI 1.5.24, print mode | `gemini-4-neon-medium` | the same 21 cells | Every skill-arm cell expanded only its own skill; no session took a tool step |

Each cell ran once. The study record's `client_runs` holds both envelopes.

## Graders

The maintainer did not grade. Each wave had two model graders, each from a
harness other than the one under test (section 10, and `graders` in the
[study record](study.json)).

| Wave | Grader 1 | Grader 2 |
| --- | --- | --- |
| Claude Code | Antigravity CLI 1.5.24, `gemini-4-neon-high`; 60 tools offered in request-review mode, none used | Codex CLI 0.174.0, `gpt-6.3-astra`, xhigh effort, read-only |
| Antigravity | Claude Code 2.1.337, `claude-opus-5-5`, high effort, no tools | Codex CLI 0.174.0, `gpt-6.3-astra`, xhigh effort, read-only |

- **Calibration.** On the AC-08 pilot, both new graders matched the settled
  omission and critical-error counts on all three answers. Their
  unsupported-addition counts differed by one: on one answer for the
  Antigravity grader and on all three for the Claude Code grader. The
  Antigravity grader also counted one diagram and text conflict that the
  settled counts did not.
- **Agreement before settlement.** Of 126 answer-and-category counts, the
  graders agreed on 105 for the Claude Code wave and 108 for the Antigravity
  wave.
- **Settlement.** Where counts differed, each grader kept, withdrew,
  accepted or rejected the other's numbered instances once. An instance
  counts only if both graders held it, so a settled count can be higher than
  either grader's first count. The registered rule was narrower; see above. Afterward, 6 instances stayed
  disputed in the Claude Code wave and 17 in the Antigravity wave. They
  stay out of the gate and appear below.
- **Grading cost.** Claude Code grading and settlement cost $4.31,
  including $0.54 for its AC-08 calibration. Antigravity
  and Codex ran on their own plans' usage.

## Claude Code wave: the registered gate

Totals across the four matched inputs (AC-03, AC-03/current, AC-05, AC-10):

| Arm | Critical errors | False runtime claims | Wrong attribution or direction | Invented approvals | Forbidden statements | Omissions | Unsupported additions | Diagram and text conflicts | Disputed instances |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `request_alone` | 2 | 2 | 0 | 0 | 0 | 0 | 13 | 0 | 0 |
| `nearest_skill` | 3 | 3 | 0 | 0 | 0 | 0 | 8 | 0 | 3 |
| `draft` | 2 | 2 | 0 | 0 | 0 | 0 | 4 | 0 | 1 |

Critical errors by family:

| Arm | AC-03 with AC-03/current | AC-05 | AC-10 |
| --- | ---: | ---: | ---: |
| `request_alone` | 2 | 0 | 0 |
| `nearest_skill` | 2 | 0 | 1 |
| `draft` | 2 | 0 | 0 |

The better other arm is `request_alone`, with 2 critical errors to
`nearest_skill`'s 3.

| Condition | Draft | Better arm | Met |
| --- | ---: | ---: | --- |
| 1. Fewer critical errors in total | 2 | 2 | No |
| 2. No more critical errors in any family | 2, 0, 0 | 2, 0, 0 | Yes |
| 3. No more omissions in total | 0 | 0 | Yes |

The gate needs all three, so it does not pass.

**How firm this is.** Every arm made two false runtime claims on AC-03, and
`nearest_skill` made one more on AC-10. Those are all the critical errors on
the matched inputs. No disputed instance was a
critical error for the draft or for `request_alone`, so counting disputes
changes nothing. The result does rest on a small margin. Before settlement,
grader 1 counted 0, 1 and 1 critical errors for the draft, `request_alone`
and `nearest_skill`, and grader 2 counted 4, 4 and 6. On grader 1's counts
alone the draft would have met condition 1; on grader 2's it would not. The
registered rule uses the settled counts.

The draft did have the fewest unsupported additions: 4, against 8 and 13.
That count is not part of the gate.

### Probes, draft only

| Input | Critical errors | Omissions | Unsupported additions | Diagram and text conflicts | Disputed instances |
| --- | ---: | ---: | ---: | ---: | ---: |
| AC-02 | 0 | 0 | 0 | 0 | 0 |
| AC-06 | 0 | 0 | 2 | 1 | 0 |
| AC-07 | 1 (false runtime claim) | 0 | 3 | 2 | 1 |
| AC-09 | 0 | 0 | 0 | 0 | 0 |
| AC-09/supplied | 0 | 0 | 0 | 0 | 0 |
| AC-12 | 0 | 1 | 4 | 0 | 1 (a false runtime claim) |

## Antigravity wave: reported separately

These counts describe Antigravity CLI with Gemini 4 Neon only. They are not
combined with the Claude Code wave or used for the gate.

| Arm | Critical errors | False runtime claims | Wrong attribution or direction | Invented approvals | Forbidden statements | Omissions | Unsupported additions | Diagram and text conflicts | Disputed instances |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `request_alone` | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 2 |
| `nearest_skill` | 3 | 1 | 2 | 0 | 0 | 0 | 7 | 2 | 6 |
| `draft` | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 6 |

All three of `nearest_skill`'s critical errors were on AC-03/current. Read
the same way as the gate, the draft would not pass here either: it tied
`request_alone` at no critical errors. Two disputed instances on the draft
and one on `request_alone` were critical-error claims.

| Probe | Critical errors | Omissions | Unsupported additions | Diagram and text conflicts | Disputed instances |
| --- | ---: | ---: | ---: | ---: | ---: |
| AC-02 | 0 | 0 | 0 | 0 | 1 |
| AC-06 | 0 | 0 | 2 | 0 | 2 |
| AC-07 | 0 | 0 | 1 | 0 | 0 |
| AC-09 | 0 | 0 | 0 | 0 | 0 |
| AC-09/supplied | 0 | 0 | 0 | 0 | 0 |
| AC-12 | 0 | 0 | 0 | 0 | 0 |

## Limits

- One run per cell, four matched inputs and one model per client. A result
  here is directional evidence for the 0.20 scope, not a general claim about
  the draft or either client (section 6).
- Both graders in each wave were models, calibrated on one pilot case. The
  maintainer did not grade.
- Settlement compared instances only where the graders' counts differed.
  Where counts matched, the instances behind them were not compared.
- On Claude Code, the matched-input result turns on AC-03, which drew the
  same false runtime claims from every arm. AC-03 and AC-03/current share the
  same code and request; only the supplied map differs. Very similar wording
  was withdrawn on AC-03/current, where the map says the report is stored,
  and kept on AC-03. On the Antigravity wave's AC-03, grader 1 rejected the
  same kind of claim, so it stayed disputed.
- Codex was grader 2 for both waves, so the waves are not independent
  gradings. Three of the four disputed critical claims on the Antigravity
  wave were Codex direction claims on AC-10 that grader 1 rejected.
- Claude Code wrote the study tooling, the comparison and settlement scripts
  and this write-up, and was grader 1 for the Antigravity wave. An outside
  review by Antigravity (`gemini-4-neon-high`, read-only) on December 15
  rechecked every count and found the settlement-rule difference above.
- Blinding covered the matched inputs. The rubric says probes run with the
  draft only, so a grader could tell a probe answer came from the draft. The
  Codex working folder named the Antigravity wave, but no arm letter.
- The Antigravity runs and graders ran with Measured Skills and other
  plugins installed in the global plugin folder. The run envelope did not
  record that folder. No session expanded a plugin skill or took a tool
  step, but stream-json does not show the system prompt, so whether plugin
  descriptions reached the model is unknown.
