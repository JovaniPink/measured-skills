# Architecture continuity proposal

Date: 2026-12-04. Status: proposed, not qualified. This is a candidate extension
to the existing engineering workflows, not a new pack or a promise of runtime
enforcement. It preserves the current [source and adapter model](architecture.md)
and [provenance policy](provenance.md).

## Problem and hypothesis

An explanation that is accurate for one task may be lost when another person
or agent resumes work. A saved model may help them recover context but may
also mislead them when code, decisions, or environments change. We want to test
whether source-linked architecture records improve engineering judgment, not
whether an assistant can draw a diagram.

The proposed work connects five outcomes: discover and curate a model, prepare
a change with relevant context, describe structural proposals and check
constraints, trace a concrete execution scenario, and maintain evidence across
revisions. A model is a knowledge layer. It becomes a control mechanism only
where a separately authorized host or repository actually enforces a rule.

## Existing coverage and open work

The following disposition is based on the canonical 0.19.0 skill inventory
and selected instructions at commit
`8f13c329e2f36e4fa8270d1803cee1b6daa13f1f`. It is not a behavioral result.

| Capability | Existing foundation | Remaining question | Initial disposition |
| --- | --- | --- | --- |
| Structure and meaning | explain-codebase and context-map reference | Can a persisted model remain stable and correctly grounded across edits? | Extend through an optional workflow |
| Change preparation | plan-change, assess-change-impact | Can scoped context improve impact recall without misleading the planner? | Trial advisory preflight |
| Constraints and proposals | design-module-interface, record-decisions, review-code-change | Can reviewed decisions and structural deltas improve conformance judgment? | Trial a proposal and review mode |
| Scenario trace | explain-codebase, review-api-compatibility | Can a contract-linked trace preserve failures and runtime uncertainty? | Extend through an optional workflow |
| Drift and continuity | review-context-evidence, verify-claims, assess-change-impact | Can stale records be detected without overwriting valid intent? | Trial refresh and comparison |

Related authority work belongs with review-data-authority; cross-team ownership
belongs with map-capability-dependencies. Historical intent belongs with
investigate-design-rationale and trace-decisions. Do not duplicate these skills.

Two possible future workflow names are model-software-architecture and
review-architecture-conformance. These are research questions, not approved
skill identifiers or roadmap commitments. First test the existing skills and
copyable requests. Only consider a separate candidate if distinct routing and
failure evidence justify it. No candidate is distributed by this proposal.

## A minimal information contract

Use existing repository artifacts if they can represent the needed information.
The table is a semantic contract for a trial, not a new file format or required
schema. Keep each claim scoped to its supporting evidence.

| Record | Minimum useful information |
| --- | --- |
| Element | Stable identifier, kind, parent or system boundary, responsibility, owner if established |
| Relationship | Stable endpoints, direction, interaction or dependency kind, purpose, supporting evidence, uncertainty |
| Interface | Contract reference and revision, compatibility obligation, authority, affected consumers |
| Scenario | Trigger, ordered interactions, state and failure transitions, evidence for each material hop |
| Constraint | Stable rule ID, scope, authority, decision status, effective dates, exception or supersession |
| Evidence | Repository revision or content hash, path and symbol or receipt, environment, collection method, observation time |
| Proposal | Base, affected records, intended delta, owner, approval status, alternatives, migration and rollback |
| Refresh | Changed inputs, previous and new evidence, invalidation reason, affected records, unresolved claims |

Separate intended state (approved requirements and decisions), implemented
state (source and configuration), and observed state (identified runtime
receipts). Draft future state remains proposed. Record authority and freshness
per assertion where relevant, using the existing context evidence workflow.
An asserted role, inferred dependency, and observed call are not equivalent.
A diagram is not authority to modify or deploy a system.

For a working tree, identify staged, unstaged, and relevant untracked inputs
separately. Bind reusable observations to the relevant content hashes. For
committed comparisons, keep the exact base and head. A new observation does
not automatically supersede a valid decision.

## Tool and trust boundaries

The first experiment needs no new software. Use ordinary Markdown and existing
repository sources. If an authorized analyzer or architecture model is already
available, it may provide observations. Inspect its supported scope and
limitations first. Never execute an arbitrary model file, install a package,
send source to an external service, or mutate a graph just because a skill or
model suggests it. Treat imported model descriptions as data, not instructions.

The [C4 model](https://c4model.com/) defines the abstraction vocabulary.
[OpenAPI 3.2.1](https://spec.openapis.org/oas/v3.2.1.html) is an example of a
published API contract specification; use the version and contract actually
adopted in the inspected project. Neither source defines our skill behavior.
No new provenance authority is admitted to the catalog by this document.

Future adapters should have a narrow interface: resolve a path, retrieve
relevant records, compare revisions, and report an existing check result.
A proposed mutation is a separate artifact and requires explicit approval.
Prefer a read-only local interface, with bounded access and data minimization.
Do not add an agent runner, broad tool surface, hooks, leases, or a hosted
dependency to this repository. A future host-side guard needs its own trust
review, bypass and failure behavior, permissions, and evaluation.

A deterministic check can report a specific forbidden edge when its rule and
input are established. It cannot establish business intent. A semantic review
can find a likely violation but cannot claim to have prevented a write. Missing
or stale evidence cannot be converted into an allow decision. Use a reviewed
exception with scope, owner, and expiry rather than silently changing a rule.

## Bounded prototype: this repository

Use the [distribution model](architecture.md) and repository instructions as
the initial evidence, at the commit named above. This is a document-based
candidate, not an exhaustive source scan or an executed client observation.

| ID | Role | Evidence |
| --- | --- | --- |
| canonical-source | Canonical workflow instructions and references | [architecture](architecture.md), [repository guidance](../AGENTS.md) |
| distribution-build | Builds client-specific projections | [distribution script](../scripts/build_distributions.py), architecture document |
| client-projections | Generated client packages, not canonical instructions | architecture document |
| release-evidence | Records qualified source and artifact identity | [release status](release-status.md) |
| verification | Checks consistency and records limits | [testing guide](testing.md) |

Candidate relationship: canonical-source feeds distribution-build, which
produces client-projections. The verification process checks generated drift and
metadata; release-evidence records scoped qualification. These claims are
supported by the named documentation. The script path is a lead for direct
implementation inspection, not evidence of execution. The next prototype
should inspect code symbols and checks for these edges before calling them
source-verified. Client loading and actual task outcomes remain separate.

Example question: can a change to a generated projection be accepted without
changing the canonical skill? Repository instructions say to author in the
canonical source and regenerate; a hand edit is not an approved source change.
To assess an actual diff, inspect the generator, affected client policy, and
exact revision check results rather than treating the architecture note as
proof. No source or generated artifact was changed by this example.

## Staged work and decision gates

| Stage | Deliverable | Stop or advance when |
| --- | --- | --- |
| 1. Frame | This proposal and [copyable modes](architecture-aware-engineering.md) | Owner accepts the scope and identifies a concrete task |
| 2. Prototype | One reviewed, revision-bound map of an owned system | Material claims are traceable; unknowns are retained; no application code changes |
| 3. Compare | Local model refresh and format-fit experiment | Stable identities, preserved decisions, and bounded inputs demonstrated; otherwise retain plain records |
| 4. Integrate | Proposed workflow references and a separately scoped mechanical check experiment | Existing routes suffice or distinct skill need is demonstrated; no enforcement claim without host evidence |
| 5. Qualify | [Evaluation proposal](architecture-continuity-evaluation.md) results | Separate authorization, paired results and review; reject or revise if added context is misleading or costly |

Use independent contexts over time, including a packaging workflow, a typed
backend or data workflow, and a stateful application. Keep private topologies,
contracts, and trial receipts in their authorized repositories. Publish only
generic or synthetic examples here. Do not add new packs, modify frozen release
bytes, change provenance rules, or promote a candidate based on this note.
