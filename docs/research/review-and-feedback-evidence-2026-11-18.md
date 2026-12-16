# Design basis for the review and feedback direction

Observed November 18, 2026. This note separates external platform documentation,
engineering hypotheses, and our product decisions. It supports the
[systems review guide](../review-systems-thinking.md) and
[feedback-loop guide](../prompt-feedback-loops.md). Design hypotheses motivate
testing these workflows; they do not establish Measured Skills performance.

## Why review bottlenecks need direct measurement

Higher pull-request volume from coding assistants does not automatically mean
faster delivery or fewer defects. When changes arrive faster than reviewers can
inspect them, submission-to-merge latency grows and review queues can stall even
while code generation speeds up. Elapsed submission-to-merge time also differs
from hands-on reviewer labor, and review activity is not a direct measure of
shipped defects. Teams need their own baseline and population measurements
before assuming a workflow change improved outcomes.

## Engineering principles and bounded limits

| Question | Basis for the Measured Skills design | Limit to keep visible |
| --- | --- | --- |
| Does review include understanding? | Code review checks both correctness and shared team understanding of contracts, tradeoffs, and recovery paths. | Treating understanding as a goal does not prove that a given prompt or skill preserves it. |
| What should a review examine? | [Google review guidance](https://google.github.io/eng-practices/review/reviewer/looking-for.html), read November 18: design, context, complexity, and test usefulness. | Organizational guidance is not a measured effect for this catalog. |
| Does self-critique always help or fail? | Unverified self-critique can miss reasoning flaws, while separate feedback passes can improve drafts on some tasks. | Test the actual loop against observable checks instead of assuming universal failure or success. |
| Can a model judge favor presentation? | Pairwise judges can show position and verbosity biases; hiding labels and swapping response order surfaces order inconsistency. | Order swapping and tie-folding do not remove every judge error. |
| Can rubric edits skew scores? | Editing grading criteria can shift judge preferences even when an older benchmark still passes. | Calibrate rubric changes separately against human anchors rather than assuming stability. |
| Are implicit signals ground truth? | Retries, edits, and abandonment carry selection bias and lack definitive negative labels. | More interaction events do not automatically mean more reliable labels. |
| Do judge scores need uncertainty? | Imperfect judges and small calibration sets add bias and variance on top of task-level variation. | No universal sample size or margin follows from general rules alone. |

## Product decisions

We keep the promise **Review the change. Understand the system.** The concrete
offer is a set of scoped requests and optional reusable guidance for preparing a
change, examining its system effects, resolving feedback, and learning from
confirmed outcomes. These artifacts are inspectable before a user copies them.

We add two distinct learning paths: bounded recovery within a task, and reviewed
changes to instructions and evaluations across versions. We retain human judgment
over requirements, important design tradeoffs, and the evaluator itself. These
are design decisions to test, not proven causal outcomes.

Unverified numerical defaults for retry counts, feedback density, dataset
shares, sample sizes, agreement scores, non-inferiority margins, and canary
limits are not adopted as universal rules. A policy needs its task, denominator,
risk tolerance, evidence, and owner.

Marketing may describe the workflow and the evidence it asks users to inspect.
It may not claim that Measured Skills removes a bottleneck, reduces review time,
prevents loss of expertise, or has a proven return. Those require
product-specific observations with a baseline and stated limits. The website's
categorical interactions cannot measure engineering outcomes or prompt quality.

## Technical corrections to proposed CI and model examples

The [GitHub pull-request API](https://docs.github.com/en/rest/pulls/pulls) exposes
`changed_files` as a count. Path-based calibration decisions need an actual file
list or a validated comparison, including a distinct failure state. A skipped
job is not automatically evidence that calibration was unnecessary.

The [Claude versioning documentation](https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions)
identifies generation 4.6 dateless IDs as fixed versions. Do not invent an
unverified dated suffix. Record a provider-documented identifier and the observed
execution configuration; do not infer stability from naming shape. Fixed weights
and identical serving behavior are separate claims.

The [feedback-loop guide](../prompt-feedback-loops.md) applies these corrections
without installing an evaluation service, enabling telemetry, or creating a paid
CI job. Existing evidence and authorization boundaries remain in force.
