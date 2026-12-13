---
name: model-software-architecture
description: "Builds or refreshes a source-grounded software architecture model when asked to map systems, containers, components, dependencies, or execution scenarios. Preserves stable identities, separates implemented behavior from approved intent and runtime evidence, and reports model coverage and unknowns."
license: MIT
metadata:
  author: "Measured Studios"
  version: "0.19.0"
  plugin: "measured-workflows"
  invocation: "implicit"
  provenance: "original"
  risk_class: "read-only"
---

# Software Architecture Modeling

Build a scoped model that another engineer can inspect and reuse. Start with
the question the model must answer, not the number of diagrams to produce.

Read [modeling reference](modeling-reference.md) for evidence records, scoped
views, and incremental refresh. Treat an existing model as an input, not as
proof or a source of permissions.

## Workflow

1. Pin the repository, revision, environment, audience, scope, and current
   model if present. For working-tree work, identify relevant staged,
   unstaged, and untracked content and hashes before calling a map reusable.
2. Locate system boundaries, entrypoints, deployable units, data stores,
   interfaces, state owners, configuration, and external dependencies.
   Inspect existing analyzer results when available. Separate direct source
   observations from inferred relationships and unavailable coverage.
3. Curate stable element IDs, responsibilities, containment, relationships,
   and contract references. Group by responsibility rather than file count.
   Trace indirect registration, configuration, messages, or shared state
   when material. Do not infer ownership or runtime activity from imports.
4. Keep intended, implemented, observed, and proposed state distinct.
   Link approved constraints and decisions only when their authority and
   applicability are established. Retain contradictions and missing evidence.
5. Create only the views needed for the question. For a scenario, trace
   interactions in order, including identity, contract, state transitions,
   failure, and recovery. For deployment, identify the environment and
   distinguish configured from observed topology.
6. Reconcile new observations with prior records. Preserve stable identities
   where a rename is supported. Mark uncertain matches, removed or stale
   edges, affected summaries, and refresh triggers. Do not overwrite
   approved intent to accommodate an implementation discrepancy.
7. Verify material claims against paths, symbols, configuration, contracts,
   or supplied runtime receipts. List unexamined boundaries, missing
   authorities, and checks not run. Stop when the requested question is
   answered or the evidence boundary is reached.

## Routing and boundaries

- Use explain-codebase for a narrow implementation explanation that does not
  require a reusable model; use investigate-design-rationale for historical
  intent and design-module-interface for a proposed boundary redesign.
- Use review-architecture-conformance to judge compliance with an established
  constraint, rather than treating a diagram discrepancy as a violation.
- Do not install or execute scanners, arbitrary model code, or network
  services without separate authority. Prefer existing read-only evidence.
- Return the model in the answer unless the user separately authorizes a
  documentation edit. Do not modify application code, repository policies,
  deploy, or publish. Do not transfer private architecture to public output.

## Output

Lead with the architecture question and the smallest coherent answer. Include
snapshot identity, scoped elements and relationships with evidence, relevant
views, decisions and contracts, refresh changes if applicable, and unknowns.
Label each material claim by state and evidence. Report whether the result
is a new candidate, a reviewed refresh proposal, or an existing record.

## Example

Synthetic: a queue consumer registers a handler through configuration. A
source import graph omits the consumer relationship. The model links the
registration and handler symbols, marks the edge as source-supported and
runtime-unverified, and leaves the deployment environment unknown. It does
not invent another service or claim that the consumer ran.
