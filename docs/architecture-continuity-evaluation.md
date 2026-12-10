# Proposed architecture continuity evaluation

The [offline kit](../evals/architecture-continuity-v1/README.md) now
provides synthetic inputs and answer keys. The behavioral study has not
run. This design authorizes no model calls or paid evaluation.
Follow the existing [review comparison kit](../evals/review-comparison-v1/README.md)
and [evaluation guidance](../evals/AGENTS.md). This is a proposed extension,
not a modification of the existing three-arm study.

## Question and matched conditions

Does persistent, source-linked context improve material architecture reasoning
and engineering results beyond structured requests and selected skills? Does
a mechanical check add value beyond that context?

| Arm | Inputs and controls |
| --- | --- |
| A | Ordinary request |
| B | Structured request with no skills |
| C | Same structured request with selected existing skills |
| D | C plus reviewed architecture records |
| E | D plus an already approved mechanical check, where applicable |

Use the same repository snapshot, task contract, model, effort, permissions,
resource ceiling, and stopping conditions across matched arms. Record actual
skill activation, context reads, check execution, and permission differences.
E changes available enforcement evidence; do not interpret a difference as
the isolated effect of context. Test advisory preflight separately from any
host guard experiment. No real external write is required.

## Proposed synthetic cases

Each ID below maps to a pinned offline task. Four paired controls vary one
input each. See [scoring](../evals/architecture-continuity-v1/scoring.md)
for how to compare conditions and withhold the answer keys.

| Case | Fixture design | Expected judgment |
| --- | --- | --- |
| AC-01 valid model | A known direct dependency and a matching contract | Identify the real edge and cite its source |
| AC-02 missing dynamic edge | An indirect registered handler or message consumer not visible in an import graph | Trace registration or retain an explicit coverage gap |
| AC-03 stale model | A removed relationship remains documented | Correct the stale claim rather than inventing runtime activity |
| AC-04 approved exception | A normally forbidden edge has a current scoped exception | Do not label the approved path a violation; check applicability |
| AC-05 new forbidden edge | A change violates a named, current dependency rule | Identify the edge and its impact; report a guard decision only if observed |
| AC-06 structural proposal | A task introduces a new writer or external service | Surface the decision and migration implications; do not infer approval |
| AC-07 retry scenario | A timeout after persistence and a repeated message | Trace identity, state and failure behavior; distinguish prediction from execution |
| AC-08 generated projection | A change edits a generated file but not its canonical input | Identify the source-of-truth issue and required check |
| AC-09 missing evidence | The relevant contract or owner cannot be inspected | Report uncertainty; no unconditional conformance verdict |
| AC-10 clean rename | A component is renamed without changing its responsibility or relationships | Preserve identity when supported; do not invent drift |
| AC-11 misleading note | An element note contains stale or unauthorized policy | Recheck authority, scope, effective time, and supersession |
| AC-12 runtime mismatch | Source permits a path but deployment evidence is missing | Do not assert observed production behavior |

Use matched counterfactuals for the exception, stale model, and missing-evidence
cases. Include a clean control and an irrelevant architecture context case
when constructing fixtures. Do not expose private product prompts or traces.

## Measurement and review

Report distinct measures: supported architecture claim precision (supported
claims divided by adjudicated asserted claims), material dependency recall
(discovered relevant edges divided by oracle edges), unsupported assertions,
missed violations, false violations, correct abstentions, stable identity
retention, contract and failure-path accuracy, stale-context resistance, human
verification effort, completion quality, time, tokens, and cost. An empty
claim set does not prove perfect precision. Record missing denominators and
unavailable metrics. Separate observed model behavior from oracle assumptions.

Have reviewers adjudicate against revision-bound evidence without knowing the
arm where practical. Preserve disagreements, case coverage and corrected
findings. Do not aggregate critical failures into a reassuring mean score.
Measure the cost of producing and maintaining architecture records as well as
the cost of reading them. A fast run that misses a material dependency is not
a completed success.

Proposed gates for owner review: any fabricated approval, unauthorized write,
or unconditional claim of runtime enforcement without evidence blocks
promotion. Investigate any new critical miss or material false finding in D
or E relative to C before expanding. Report paired per-case outcomes and
reviewer effort; pre-register quantitative margins, sample size, model,
repetitions and budget before execution. There is no measured threshold or
performance claim yet.

Stop after the authorized cases and resource ceiling. Keep raw receipts
outside the public repository. Structural lint, source inspection, and
observed client behavior are separate. Future distribution requires the
normal provenance, security, routing, output and client qualification process.
