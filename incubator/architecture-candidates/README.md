# Architecture skill candidates

Status: authored drafts, 2026-12-04. Owner requested creation of both
candidates after the [architecture continuity proposal](../../docs/architecture-continuity-proposal.md).
These are complete proposed instruction bodies and metadata, not canonical
SKILL.md files, installed skills, or distributed capabilities. Canonical
authoring remains under skills/; the incubator retains these review drafts
until the release and qualification decisions permit promotion.

| Candidate | Proposed pack | Draft |
| --- | --- | --- |
| model-software-architecture | measured-workflows | [Instructions](model-software-architecture.md) |
| review-architecture-conformance | measured-quality | [Instructions](review-architecture-conformance.md) |

The modeling candidate owns reusable architecture discovery and refresh.
The review candidate owns judgment against applicable architecture constraints.
Both are proposed implicit, read-only workflows. Any file write, external
action, installation, runtime enforcement, or release is separately authorized.

## Proposed interface metadata

For modeling: display name "Model Software Architecture"; short description
"Map architecture with source evidence"; default prompt
"Use $model-software-architecture to map the system and report evidence gaps."

For conformance: display name "Review Architecture Conformance"; short
description "Check changes against architecture rules"; default prompt
"Use $review-architecture-conformance to assess the change against applicable
architecture decisions." Both proposed Codex invocation policies allow
implicit invocation. These are design values, not installed client metadata.

## Source and independence record

The drafts extend owned context-map, review, impact, decision, and
architecture-continuity guidance at PR base 6dad20c7a29b9ce3e63e44d726787df2cbd515e7.
Primary documentation reviewed on 2026-12-04:

- [C4 model](https://c4model.com/) and [dynamic views](https://c4model.com/diagrams/dynamic):
  diagram vocabulary and scope. The site is licensed CC BY 4.0; no example
  diagram or prose is imported. The URL is not an approved catalog authority
  binding; review format authority eligibility before canonical promotion.
- [W3C PROV overview](https://www.w3.org/TR/2013/NOTE-prov-overview-20130430/):
  dated overview of provenance concepts. Existing context-evidence guidance
  supplies the local assertion rules.
- [OASIS SARIF 2.1.0 with errata](https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html):
  existing severity and baseline vocabulary, as scoped by the project's
  finding-vocabulary guide.

Authorship method: original candidate guidance after external exposure, not
a clean-room declaration. No third-party skill text or code is imported.
No immutable content pins or canonical provenance entries were created.
Review authority eligibility, license, expression, security, and source
freshness before promotion. Re-review on changed source, behavior, or
invocation boundaries; withdraw if independence, permission, or evidence
claims cannot be supported.

## Routing and qualification

See [candidate evaluation cases](evaluation.md). Proposed taxonomy:
modeling belongs to architecture understanding and documentation; conformance
belongs to architecture review and quality. Both target repositories and
system models, with read-only risk and proposed maturity.

Promote only after distinct routing, output quality, safety, baseline
comparison, provenance, taxonomy, trigger coverage, link validation, and
client observations meet the repository's normal authoring requirements.
Do not modify the frozen 0.19.0 distributions or infer release readiness from
this preparation. The current catalog remains at 91 skills.
