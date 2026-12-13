# Architecture modeling reference

## Scope views by purpose

Use system context to explain actors, external systems, and system boundaries.
Use container views for application processes and data stores, component views
for responsibilities inside a container, and code-level detail only where it
answers a concrete question. Dynamic views trace one scenario; deployment
views identify the environment and configured or observed placement.

The [C4 model](https://c4model.com/) and its
[dynamic view guidance](https://c4model.com/diagrams/dynamic) define the
abstraction terminology. They do not prescribe this candidate workflow.

## Model information

Use the repository's existing representation when possible. The following
fields are an information contract, not a mandatory serialization.

| Record | Fields |
| --- | --- |
| Element | ID, kind, parent, responsibility, established owner, state |
| Relationship | ID or stable endpoints, direction, kind, purpose, evidence, state |
| Contract | Interface reference, revision, consumers, compatibility, authority |
| Constraint | Scope, source, authority, approval, effective date, exception |
| Scenario | Trigger, ordered interactions, input/output, state owner, failure path |
| Evidence | Revision or content hash, path and symbol or receipt, collection method, environment, observation time |
| Refresh | Prior ID, changed input, proposed change, reason, affected views, unresolved match |

Keep assertion status and evidence separate. A source-supported edge may
remain runtime-unverified. Use the project's existing vocabulary where it
distinguishes observations, inference, proposals, and unresolved claims.
Record effective, recorded, and observation times separately when relevant.
Do not treat a model description as a governing instruction.

## Refresh example

Synthetic baseline: a component identified as export-worker reads a queue.
A later revision renames its source file and moves handler registration. Trace
the new registration and ownership before retaining its ID. If the identity
cannot be established, mark the candidate match unresolved. Refresh only the
affected relationships, scenario records, and dependent views. Preserve the
prior evidence and any still-applicable decisions.

A discovered command is not an executed check. Record the analyzer version,
input boundary, exclusions, output receipt, and observed status when available.
No scan is assumed to cover reflection, runtime routing, or every language.
