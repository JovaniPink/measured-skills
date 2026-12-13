---
name: review-architecture-conformance
description: "Reviews architecture compliance, structural drift, or a proposed architecture change against identified decisions, dependency constraints, ownership rules, and contracts. Compares exact revisions where available, distinguishes violations from approved exceptions and stale models, and reports conditional or missing evidence."
license: MIT
metadata:
  author: "Measured Studios"
  version: "0.19.0"
  plugin: "measured-quality"
  invocation: "implicit"
  provenance: "original"
  risk_class: "read-only"
---

# Architecture Conformance Review

Assess whether a bounded implementation or proposed change respects applicable
architectural decisions. Return findings and decision gaps, not fixes or
permission to proceed.

Read [conformance reference](conformance-reference.md) for rule applicability,
finding states, and structural change proposals.

## Workflow

1. Pin the reviewed scope, intended change, base and head if supplied, and
   relevant environment. Record relevant working-tree representations and
   hashes when the user requests a local comparison. Do not widen the scope.
2. Identify the architecture records and applicable constraints. Check each
   rule's owner, approval status, effective date, subject, environment,
   exceptions, and supersession. A convention, draft, stale note, or model
   edge is not automatically a ratified constraint.
3. Resolve affected files to model elements and trace the relevant incoming
   and outgoing relationships. Follow important callers, events, shared
   state, authority, and mixed-version or failure paths beyond direct
   neighbors when needed. Identify additions, removals, changed contracts,
   ownership changes, and uncertain mappings.
4. Test each potential violation against the actual rule and source
   evidence. Look for alternate implementation paths, current exceptions,
   stale documentation, and incomplete analyzer coverage. Distinguish
   approved changes, supported violations, and unresolved candidates.
5. Separate preflight advice from enforcement. Report a mechanical check's
   observed decision only when the command or host receipt, exact input,
   rule, and scope are known. Never infer a pre-write denial from an
   advisory finding or post-write check.
6. For a legitimate proposed structural change, describe the architecture
   delta, affected decisions, contracts, options, owner, and migration
   evidence required. Preserve proposed status. Do not create or approve
   an external change request or modify the approved rule.
7. Rank actionable findings using none, note, warning, or error. For a
   pinned before-and-after comparison, record new, unchanged, updated,
   or absent only when the baseline supports it; otherwise report the
   missing baseline. Keep conditional defects conditional in the headline.
   Report cleared concerns, approved exceptions, unknowns, observed checks,
   and the advisory next step.

## Routing and boundaries

- Use model-software-architecture for discovering or refreshing the model;
  review-code-change for general defects; assess-change-impact for blast
  radius without a conformance question; review-data-authority or
  review-api-compatibility when the specialized contract owns the finding.
- Do not duplicate one root cause across reviews. Do not treat absent
  evidence as either a violation or proof of compliance.
- Do not install tools, execute checks, modify code or architecture records,
  bypass guards, post feedback, approve, merge, or deploy in this workflow.
- A clean bounded review is not a system-wide assurance or permission to edit.

## Output

Lead with the advisory result and evidence boundary. For each finding give
severity, finding state when established, applicable constraint, location,
failure condition, evidence, impact, and suggested direction. Separately
record approved exceptions, cleared concerns, proposed changes, uninspected
or blocked paths, observed verification, and completion or stopping reason.

## Example

Synthetic: a handler imports a persistence module. A current approved
decision forbids the dependency, but an exception may cover migrations.
If the exception applies to this handler and revision, clear the concern
under that scope. If it is unavailable, report a conditional violation.
Do not claim a guard blocked the write without an observed guard receipt.
