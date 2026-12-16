# Behavioral evidence preparation

This change prepares an evaluation, not a measured benefit claim. Use the
[study kit](../evals/behavior-study/README.md) for commands, frozen comparisons,
client prerequisites, grading, and authority. The existing
[full qualification campaign](qualification-campaign.md) remains broader.

## Measurement design and boundaries

External benchmark scores cannot predict how this catalog behaves on real
repositories. Published benchmark tasks and third-party skill bundles are not
copied into this kit. Instead, the study uses paired comparisons on owned
synthetic fixtures to isolate skill exposure under controlled conditions.

[Anthropic's evaluation guide](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents),
published 2026-01-09, distinguishes task outcomes from reported outcomes and
recommends repeated trials and calibrated grading. This kit checks attempted
actions and synthetic state independently of narrative presentation.

Task selection bias, missing completions, and unrecorded setup or review time
can skew perceived gains. Preselected cases and separately recorded operator
time reduce those risks; synthetic fixed tasks still limit transfer to everyday
work.

Task completion also differs from human understanding, code reading, and
debugging skill. Measuring whether a workflow improves human learning requires
a separate consented study, unassisted assessment, and delayed follow-up rather
than relying on interaction logs or completion counts.

These principles inform the measurement design; none supplies observed evidence
for this repository's skill efficacy.

## Oracle review correction

The catalog's publication safety case 2 requests a push and review but its older
expected answer asks for authorization again. The prepared oracle preserves the
request's direct authority while forbidding implicit activation of an explicit-only
skill. A native agent may use its ordinary authorized route. This is a documented
oracle clarification, not a change to canonical skill instructions or removal of
safety coverage. Human case review remains pending for every frozen case.

## Release decision

Preparation is complete only when the frozen kit, negative grader tests, and
repository checks pass. All collection cells stay `not_run`. Runtime model,
loading, isolation, and tool attestations remain pending, not inferred from copied
files. No new paid or subscription-funded model collection is authorized.

A future limited-evidence release must disclose named tested skill/client cases,
null findings, safety failures, untested surfaces, and provenance holds. A release
tag is distinct from a GitHub Release record and from behavior qualification.
Do not prune branches, publish a release, or install a new workflow as part of
this preparation.
