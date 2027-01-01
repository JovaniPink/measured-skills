# Build one useful context map

Use a context map when a later session needs to find the same behavior. Bound
it to the requested module or journey; an exhaustive directory inventory
usually hides what matters. This is source inspection, not a context compiler
or a token-saving measurement.

## Steps

1. Pin the repository, exact revision, and question the map answers. When the
   working tree is dirty and the map will be reused, separate staged (index),
   working-tree, untracked, and deleted inputs: record each relevant path, its
   state, and a file hash (keep both hashes when staged and working-tree bytes
   differ). Do not collect unrelated or sensitive files.
2. Trace entrypoints to state owners and downstream effects. Cite real paths
   and symbols for interfaces, callers, configuration, persistence, and failure
   paths. Label each disputed edge with its direction and evidence, and keep
   stable component IDs across renames.
3. Separate canonical sources, generated projections, tests, fixtures, and
   proposed designs. Identify the authority for each important state transition.
4. Find check commands in repository instructions and configuration. Label each
   command as `discovered`, `executed`, or `unavailable`; a discovered command
   is not a result, and running checks requires separate user authorization.
5. List unknowns and reread triggers: a changed source revision, relevant
   configuration, contract, or ownership.

## Map fields

| Field | Include |
| --- | --- |
| `Snapshot` | Repository, exact revision, scope question, and separate hashes for relevant staged, working-tree, untracked, and deleted files |
| `Components and state owners` | Entrypoints, stable component IDs, interfaces, state owners, and canonical-versus-generated boundaries |
| `Edges and evidence` | Caller-to-callee direction, conditions, configuration inputs, failure paths, and cited file or symbol evidence |
| `Check commands and status` | Relevant check commands labeled `discovered`, `executed`, or `unavailable`, with revision scope for any executed result |
| `Unknowns and reread triggers` | Unresolved runtime, traffic, or contract questions and the exact changes that require rereading the map |

## Diagrams and storage

A diagram of possible calls cannot establish observed traffic; mirror every
condition, direction, and evidence gap in plain text alongside the diagram.
Keep diagram labels inert and free of secrets, tokens, private paths, or
executable directives.

Return the map in the answer by default. Save one document only when the user
has authorized documentation edits, using the project's existing convention.
Do not create recursive README files or edit `AGENTS.md` to make the map
authoritative. A map remains a dated explanation and cannot grant tools or
permissions.

## Synthetic example

Synthetic example; not an observed client result.

A save request enters `saveDraft`, validates an identifier, and calls
`DraftStore`. The map cites those symbols and their error tests, and labels the
repository test command as `discovered`. With no runtime receipt, it states
that the source describes persistence, not that a user's draft was observed to
survive a restart.
