---
name: explain-codebase
description: "Explains existing code when asked how a request flows, where behavior lives, or what a module does; grounds the explanation in current files rather than inferred historical intent."
license: MIT
metadata:
  author: "Measured Studios"
  version: "0.19.0"
  plugin: "measured-workflows"
  invocation: "implicit"
  provenance: "original"
  risk_class: "read-only"
---

# Codebase Explanation

Explain mechanics from the code that exists now.

Read [context map](references/context-map.md) when the explanation must support later navigation or a resumed session.

## Workflow

1. Clarify the behavior or path the user wants explained and bound the relevant component.
2. Locate entrypoints, public interfaces, owners of state, configuration, and the main callers and consumers.
3. Trace control flow and data flow separately. Name validation, transformations, persistence, concurrency, retries, and error paths where present.
4. Cite concrete files and symbols. Distinguish runtime code from tests, fixtures, generated output, documentation, and proposed designs.
5. Verify important claims through tests, call sites, configuration, or safe execution when appropriate and authorized.
6. Check each material claim against the evidence below. Explain the smallest coherent model first, then add edge cases and uncertainty.

## What the evidence supports

- **Source** shows what a path can do. Cite the caller, callee, condition, and direction of data flow. A call alone proves neither execution nor success.
- **Configuration** shows what would be selected under stated inputs. Check defaults, overrides, and flags before naming the effective choice.
- **Test** code describes an expectation. A passing result covers only the exercised assertions, revision, environment, and test doubles.
- **Runtime** requires an observed execution. Tie a result to its request or trace, environment, and time. Distinguish an attempt from a completed effect.
- **Deployment** records can identify a deployed revision. Check traffic separately. To say a live request took this path, connect that request to the serving revision and the observed effect.
- **Unknown** applies when a link is missing or sources conflict. State the narrow fact supported, what is unresolved, and which observation would settle it.

For a change, compare both revisions and check any map against each one. Follow stable IDs through renames. Say which relationships changed and which stayed the same. Keep conclusions local to the inspected callers.

## Boundaries

Use `investigate-design-rationale` for historical intent or why a design was chosen.

- Current code can establish mechanics, not historical intent. Label rationale as inference unless direct evidence supports it.
- Do not change code merely because the explanation reveals a defect or awkward design.
- Do not imply that an unexecuted path, configuration, or deployment is active.

## Output

Lead with the answer. Use the shortest format that retains the required evidence and limits; expand when requested or needed. The items below describe required content, not mandatory headings.

Lead with a plain-language summary, then provide `Entrypoints`, `Flow`, `State and ownership`, `Interfaces`, `Failure paths`, `Evidence`, and `Unknowns`.

## Example

Synthetic example; not an observed client result.

A diff shows that the export function now calls archive.store(report) where it used to call printer.print_report(report). The supplied diagram still points to the printer.

Explain that the diagram's export edge is stale for this revision. Whether the change serves traffic, any report reached storage, or other callers still print remains unknown. A trace tied to the serving revision and a matching storage receipt could confirm one report's delivery.
