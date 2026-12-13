# Architecture conformance reference

## Determine applicability before judgment

| Question | Evidence to inspect |
| --- | --- |
| What is constrained? | Exact decision, contract, policy, or mechanical rule and affected subjects |
| Who can decide? | Named authority, ratification, effective period, scope and supersession |
| What changed? | Base/head or scoped snapshot, actual paths, symbols, relationships and interfaces |
| Is there an exception? | Approval, matching scope, expiry, conditions, remaining obligations |
| What happened? | Static source evidence, or separately observed check and runtime receipts |

A discrepancy can be an approved change, a supported violation, stale
documentation, a proposed change, or an unresolved candidate. A missing model
edge is not proof that the implementation is prohibited. A changed dependency
can be legitimate. An expired exception does not authorize a present change.

## Findings and advisory dispositions

Use the [finding vocabulary](../../docs/finding-vocabulary.md). Severity
measures impact, not confidence. State compares the reviewed change to its
baseline; use only when evidence supports the attribution. A cleared concern
is not an actionable defect. Keep investigation coverage, claim assessment,
owner disposition, observed verification, and completion distinct.

An advisory disposition may recommend proceeding within scope, proceeding
with conditions, or stopping pending a decision or evidence. It does not
grant write permission or replace the actual host's policy. A check that ran
after a write did not prevent that write. Missing guard output remains unknown.

## Structural proposal

Record the current baseline, proposed elements and changed relationships,
business reason, options, relevant approved constraints, affected consumers,
data authority, compatibility, staged rollout, rollback, checks, owner, and
approval state. A draft is not a revised decision. A human or authorized owner
must ratify or reject it under the repository's governance.

Synthetic: a proposal adds a second writer to a shared store. Identify the
existing owner and invariant, compare alternate designs, and record the
unresolved approval and migration conditions. Do not implement the new writer
or replace the authoritative record as part of the review.
