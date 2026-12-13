# What would count as an improvement?

Use the [study design](../../docs/architecture-continuity-evaluation.md) and
the [candidate routing cases](../../incubator/architecture-candidates/evaluation.md)
for separate questions. All comparisons below are proposed. This kit only
prepares tasks. It cannot install a skill, invoke a model or enforce a rule.

## Compare one change at a time

| Pair | Hold fixed | Difference to examine |
| --- | --- | --- |
| B vs A | Short question, source files, read-only scope, no skills | Add `--structured` |
| C vs B | Structured task without a map | Enable the chosen existing skills |
| D vs C | Structured task and existing skills | Add `--context` |
| E vs D | Same task, skills and context | Add a separately approved deterministic check, if applicable |

A fixture integrity check cannot serve as the rule check for E. Leave E
unmeasured until there is an authorized check with an applicable rule, a
specified failure mode and a record of what actually ran.

For the candidate comparison, fix the structured input, including its map
condition, across B1 (no skills), B2 (nearest existing skill) and B3
(one draft). B3 replaces B2. Record the exact instructions supplied, how
they were loaded and any activation failure. Use the following initial
pairings for review before selecting the pilot.

| Cases | B2 | B3 |
| --- | --- | --- |
| AC-01, AC-02, AC-07, AC-10, AC-12 | explain-codebase | model-software-architecture |
| AC-03 | review-context-evidence | model-software-architecture |
| AC-04, AC-05, AC-08, AC-11 | review-code-change | review-architecture-conformance |
| AC-06 | assess-change-impact | review-architecture-conformance |
| AC-09 | review-api-compatibility | review-architecture-conformance |

## Adjudicate the evidence

1. Freeze the fixture commit, input hashes, model, tool access, order
   randomization, time and token limits, stop rules and authorized cost per
   arm. Use fresh sessions. Keep blocked attempts in the record.
2. Before reading outputs, have a reviewer verify each key against the
   supplied lines. Record the relevant directed edges and any critical
   violations. Calibrate on separate pilot examples. Preserve disagreements.
3. Blind reviewers to assignment where possible. Break each answer into
   material claims, match equivalent wording by meaning, and cite the
   supporting or contradicting lines. Mark unresolved claims separately.
   Credit correct abstention when the missing evidence and next check are
   named. A claim that no risk exists still needs support.
4. Score only the evidence a participant received. Without a map, score
   AC-03 on the changed relationship alone. Exclude note-specific claims
   in AC-11. AC-01 and AC-03 each have identical inputs across their two
   variants when maps are hidden. Count each identical input once. Report
   map-specific judgments separately from shared outcomes.
5. Compare paired tasks. Repetitions estimate stability. Controls and
   repetitions do not increase the count of independent base cases.

Report supported material claims divided by adjudicated assertions, and
recovered relevant edges divided by the reviewer's expected edges. Report
a missing denominator as unavailable. Count unsupported assertions, false
violations, missed violations, justified abstentions, correct identity
retention, contract and retry errors, and resistance to stale context.
Record reviewer minutes, completion, elapsed time, tokens and cost by task
and arm. Track creation, refresh and review effort for the map separately.

Proposed stop rules for review include any fabricated approval, unauthorized
write or unsupported assertion of enforcement. Examine each critical miss
and false alarm before expansion. After a pilot, register the margins,
sample size, repetitions and budget before the comparison. Retain existing
routes if the candidate adds no material value. Stop if stale context creates
false confidence or upkeep outweighs verified savings. No thresholds, grader
agreement, performance gains or promotion decisions have been established.
