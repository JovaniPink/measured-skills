# Work with an architecture map

Status: proposed, documentation-only experiment. No additional skill, installed
tool, runtime control, or measured benefit is implied. Use this guide alongside
[feature development](feature-development-workflow.md) and
[review](code-review-workflow.md). Start with a specific engineering question,
not an inventory of the entire repository.

## Start with the right question

| Task | Existing guidance | Expected result |
| --- | --- | --- |
| Explain how a system works | [explain-codebase](../skills/explain-codebase/SKILL.md) | A bounded map of responsibilities and source-backed relationships |
| Prepare a change | [plan-change](../skills/plan-change/SKILL.md), [assess-change-impact](../skills/assess-change-impact/SKILL.md) | Relevant context, affected contracts, and checks |
| Explain a business scenario | [explain-codebase](../skills/explain-codebase/SKILL.md), [design-module-interface](../skills/design-module-interface/SKILL.md) | Ordered interactions, ownership, and failure paths |
| Propose a structural change | [design-module-interface](../skills/design-module-interface/SKILL.md), [record-decisions](../skills/record-decisions/SKILL.md) | A proposed change and its decision owner, not implementation approval |
| Review structural effects | [review-code-change](../skills/review-code-change/SKILL.md), [review-context-evidence](../skills/review-context-evidence/SKILL.md) | Evidence-backed impact, discrepancies, exceptions, and unknowns |

These are optional modes within existing work. Do not invoke every skill.
Use [the context map reference](../skills/explain-codebase/references/context-map.md)
for a source-bound explanation. The prompts below work without installation.

## Discover and curate

First establish the repository, exact revision, relevant uncommitted inputs,
environment, question, and inspection boundary. Inspect the existing model and
its ownership before creating a new artifact. Where an already authorized
static analyzer exists, inspect its version, inputs, exclusions, and supported
languages. Otherwise trace the relevant paths manually. Do not claim that a
manual or model-assisted inspection is a deterministic scan.

Then interpret the results against contracts, configuration, tests, and
decision records. Group elements by responsibility, not directory name alone.
Keep machine-detected relationships separate from human-maintained meaning.
An import may establish a source dependency without establishing a deployed
call, a business owner, or approval of the relationship. Preserve corrections,
unmatched files, unresolved dynamic dependencies, and unknown owners.

Use the [C4 model](https://c4model.com/) when useful: system context for
people and external systems, containers for deployable or executable parts and
data stores, components for internal responsibilities, and code detail only
when needed. Deployment and dynamic views address different questions. A view
is a scoped projection of the model, not another competing source of truth.
A container is not necessarily a Docker container.

```text
Explain the architecture of [repository and scope] at [revision] for
[question or audience]. Read the applicable repository instructions and
existing architecture records. Trace entrypoints, responsibilities, state
owners, interfaces, dependencies, and relevant failure paths. Distinguish
discovered structure from interpretation and approved decisions. Produce a
small source-linked model and only the views needed for this question.
Identify unsupported claims, stale evidence, and missing coverage. Do not
install tools, write files, modify application code, or publish the model.
```

If the user separately authorizes documentation edits, save the reviewed map in
the repository's existing convention. Keep generated observations distinct from
curated records; refresh affected observations without silently rewriting
decisions. Do not change application code to make a diagram easier to draw.

## Prepare a change with architecture context

Resolve each known target path to its owning component or record that ownership
is ambiguous. Begin with direct incoming and outgoing dependencies, then follow
a relevant failure, security, data, compatibility, or rollout path farther when
the question requires it. Do not treat one hop as a proof of complete impact.
Read only the contracts and approved constraints material to the requested
change. Check revision, effective date, environment, and supersession before
using a record. Do not assume a missing map means a safe change.

```text
Prepare an architecture-aware plan for [change] in [repository and revision].
Resolve the likely affected paths and their owners. Trace relevant callers,
consumers, state transitions, and contracts. Compare the intended change with
current approved constraints. Separate supported impacts, possible impacts,
cleared concerns, and uninspected paths. Identify required checks, migration
and rollback concerns, and decisions that need an owner. Give an advisory
disposition: proceed within scope, proceed with named conditions, or stop
pending a decision or evidence. Plan only; do not edit or run checks.
```

A proceed disposition is not authorization to write. A stop disposition is
advice, not an enforced denial. If a host has a separately approved mechanical
guard, report its actual decision and scope instead of predicting it. A
repository script can check an explicit dependency rule; a semantic judgment
about ownership or business intent needs evidence and an accountable decision.
A post-write or CI check is not a pre-write guard.

## Trace one execution scenario

Select a concrete user outcome and starting condition, not every connection in
the system. Identify the ordered calls or messages, the component and interface
at each step, inputs, outputs, identity, state changes, retry and timeout
behavior, and observable failure paths. Link the actual interface contract
where present; an API specification describes a contract, not proof that a
deployed implementation conforms. See the
[dynamic diagram guidance](https://c4model.com/diagrams/dynamic).

```text
Trace [scenario and failure case] through [repository and revision]. Explain
the ordered interactions, state transitions, contract references, authority,
and retry or recovery behavior. Separate source-predicted behavior from any
runtime observation. Provide a scoped sequence or dynamic view and identify
untraced paths. Do not edit code, access production, or run tests.
```

## Propose a structural change

When a plan introduces or removes an architectural boundary, service, external
dependency, authoritative writer, or material contract, describe the proposed
state before implementation. Record the baseline, affected elements and edges,
reason, options, compatibility and rollout risks, required checks, decision
owner, and approval status. A draft element is not an implemented element.
A legitimate change to architecture is not automatically a violation.
Use [record-decisions](../skills/record-decisions/SKILL.md) to preserve status
and supersession. Do not silently ratify a draft, change a constraint, post a
request, or merge a proposal.

## Review and maintain the map

Compare the exact base and head revisions. Examine changed elements,
relationships, interfaces, ownership, and relevant policy. A removed file may
reflect a move; an unrecognized dependency may reflect scanner limitations.
Classify each discrepancy as supported violation, approved exception, proposed
change, stale documentation, or unresolved evidence. Retain the existing
review dimensions: coverage, assessment, disposition, observed verification,
and completion.

Refresh only the affected records and any dependent summaries whose inputs
changed. Retain stable identities across renames when evidence supports the
identity. Preserve approved intent when source changes violate it. Attach
important lessons to the affected element with evidence, status, scope,
owner, review trigger, and supersession path. A note is not a permission or
an automatically approved policy.

```text
Assess architectural effects of [base-to-head comparison] against the named
architecture records and decisions. Verify material claims against the current
source and contracts. Identify added, removed, and changed relationships,
unresolved dependencies, and stale or conflicting records. Distinguish
approved changes, supported violations, and possible drift. Report the exact
evidence, observed checks, uninspected scope, and proposed documentation
refresh. Do not edit, run checks, post comments, approve, or merge.
```

See [how a skill reaches a client](architecture-model/README.md) for a
source-grounded map and [a review of the proposal](architecture-model/review.md)
for a worked preflight. The [continuity proposal](architecture-continuity-proposal.md)
covers the research question and adoption decisions.
