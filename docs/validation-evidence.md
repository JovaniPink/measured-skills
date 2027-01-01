# Validation Evidence

See the [0.19.0 packaging checks and limits](release-status.md#0190-checkpoint-on-november-27). The [client observations](client-candidate-v0.19.0.md) below retain their original scope.


Catalog 0.19.0 contains 91 canonical skills in four packs. The 0.19 discovery
and identity migration retains the 0.18 candidate as historical source. Validation
results for this change are recorded separately; earlier counts below are historical.

See the [preserved 0.18.0 candidate checks](client-candidate-v0.18.0.md). Older observations below retain their original package versions.

Start with the [September 8 Claude account repair](claude-account-repair-2026-09-08.md) for the historical 0.11 account and CLI checks. The [client support checklist](client-support.md) tracks checks still open. Earlier sections retain their named versions, dates, and failures. They do not prove that a current install works.

Current test suite: 510 regression tests.

## Workflow discovery and code explanations

[Chooser tests](../tests/test_chooser_journey.py) check the first suggested task
for each of the 22 workflows, including ordinary questions and selected
[skill cases](../evals/cases.json). A skill can serve more than one task. A
general capacity question, for example, does not supply a SQL query to diagnose.

In [the registry](../catalog/workflows.json), add a phrase to `task_phrases`
when its words need to occur together. The chooser ignores case and punctuation.
When two full phrases match, a recognized opening request takes priority. For example,
"draft a prompt to review this patch" asks for prompt drafting. The tests
check each registered task phrase, conversational openings and requests that
mention multiple tasks. A leading skill name in a request such as "use
draft-prompt to review my PR" selects workflows that use that skill as their
primary skill or command. A skill can have several such workflows.
Use `search_phrases` for terms that can also match by partial text or shared
words. Check neighboring tasks and requests that should stay unmatched.

[Evidence checks](../tests/test_workflow_depth.py) cover the written skill
and its safety examples. The tests remove clauses from each of the six evidence
rules in memory and check that every omission is detected. These checks cannot
show that a client loaded the new text or that a model made fewer false runtime claims.
The earlier visual study applies only to the versions it tested. The
[export test](../tests/test_plugin_evals.py) checks that the explanation
pack does not give away the report delivery example used in that study.

### Neighboring tasks and copied requests

The chooser tests pair requests about the same subject across all 22 workflows.
"Draft a response to the reviewer about duplicate writes" should lead to
feedback assessment. A question about whether a retry duplicates writes should
lead to replay analysis. An intermittent failure narrows general diagnosis to
the workflow with a retry budget. Eight prompts in the skill cases each serve as a
positive for one skill and a near miss for a neighbor. Historical intent has
its own skill and no dedicated chooser workflow.

For an explanation, include an improvement goal in the task to get advice.
For example, "Explain how this cache works so we can reduce stale reads."
A walkthrough alone needs no recommendations. Proposed checks and benefits
still need evidence before anyone can report them as results.

[Copy tests](../tests/test_discovery_usability.py) compare all 29 actions for
five clients with the requests at `932423ab`. They check length, placeholders,
selectors, scopes and standing limits. Each sentence must be unchanged or
accounted for by the [reviewed edits](../tests/fixtures/chooser-prompt-rewrites.json).
Two equivalent missing-skill instructions share one fallback now. The full
request still carries its limits when copied away from the chooser. A Node
test checks displayed and copied text for both styles on each client. Text checks
cannot establish human comprehension or model compliance.

## December 16 documentation originality checks

Four tests in [tests/test_docs_originality.py](../tests/test_docs_originality.py)
guard project markdown under `README.md`, `CONTRIBUTING.md`, `docs/`, `evals/`,
and `incubator/` against third-party personal or consulting blogs, online
discussion forums, academic paper portals, and third-party author attribution
phrases, and confirm that [docs/editorial-style.md](editorial-style.md) keeps
the original-authorship rule. They check repository documentation only and make
no skill, plugin, ZIP, or discovery change.

## December 15 visual study registration checks

Fifteen tests cover the [Study 2 registration](../evals/visual-review-v1/README.md#study-2-registration)
and its arms in [the plugin eval exporter](../scripts/export_plugin_evals.py).
They check the case count for each arm, which skill each family uses, that the
request-alone arm loads no pack and each skill arm loads exactly one, that
arms differ only by the sentence that loads a skill, packet bytes against the
generator and the registered hashes, withheld worked examples, copied skill
bytes, the frozen text, refusals when text or a packet moves or the pilot
overlaps the comparison, write and command boundaries, load indicators written
as portable JavaScript patterns, kept traces, and ceilings. They run no client
and record no study result.

## December 15 delta-ledger automation checks

Four tests cover [the delta-ledger helper](../scripts/update_delta_ledger.py).
They check the live repository ledger against the October 20 baseline,
mechanical hash sync across added, modified, deleted and reverted files while
preserving prior review notes, rejection of missing or non-ASCII review text
and tampered acceptance flags, and subtree summary counts. These checks do not
grant new maintainer acceptance or modify generated packages.

## December 11 distribution walkthrough checks

Five tests cover [the distribution walkthrough](architecture-model/walkthrough.md).
They check the published diagrams, directed paths and scope, citation
ranges and excerpts, changed-file mapping and the archived index. They
make no claim about which copy a client used or what readers understood.

## December 11 visual review fixture checks

Five tests cover the [visual review kit](../evals/visual-review-v1/README.md).
They check matched inputs, citation and claim integrity, separation of
participant and grading materials, text equivalents in expandable views and
escaping of untrusted text. Neither study has run.

Two December 12 tests cover the draft text under study. Its reference must
repeat the shared guide word for word, and no relative link may leave the
draft folder.

## December 10 architecture fixture checks

Five tests cover the [offline architecture kit](../evals/architecture-continuity-v1/README.md).
They check task isolation, matched inputs with maps withheld, answer key
coverage, evidence references, controlled edits and the execution boundary.
These are fixture checks. Candidate behavior and client activation remain
unmeasured.

## November 25 comparison receipt input checks

The follow-up review reproduced two exceptions from malformed receipt data:
container-valued adjudication statuses raised `TypeError`, and numeric measures
too large for the float-based summary raised `OverflowError`. The linter now
reports field-specific errors for both inputs. Two regression tests cover the
status shapes and each affected measure field. They failed before the repair
and passed afterward. No comparison arm or paid client evaluation was run.

## November 24 Antigravity pack version check

On `9b4e391a`, Antigravity CLI 1.5.16 failed strict validation for each of the
four packs because its manifest omitted the version. With the regenerated
`0.19.0` manifests, `agy plugin validate <pack> --strict --json` exited zero
for operations (11 skills), quality (26), stacks (17), and workflows (20).
Each result contained one informational note about the generic icon and zero
warnings or errors. A separately generated one-skill preview also passed.

The CLI also accepted a preview labeled `0.18.0`. The catalog's adapter
validator now checks each generated Antigravity pack against the catalog
version. A regression test covers the current, missing, and stale versions.

## November 24 prompt drafting package checks

The new read-only workflow has four positive cases, four near misses, two safety
cases, and a prepared output rubric. Installed selection and downstream task
quality have no trial result. The bundled Codex skill validator accepted all 91
canonical entries. Claude Code 2.1.316 passed strict local validation for the
generated workflows pack. Standalone `skills-ref` was unavailable on PATH, and
Codex CLI 0.169.0 exposes no standalone plugin validation command.

Antigravity CLI 1.5.16 recognized 20 skills in the generated workflows pack,
including the new entry by inventory comparison. Its normal validator passed
with a warning about the missing plugin version. Strict validation failed on
that warning both here and on the 19-skill pack from `610bc7ea`. The CLI reports
that its marketplace requires a version to list a plugin. Marketplace listing
and installed behavior remain unverified.

## November 19 comparison kit receipt and fixture repairs

A follow-up review of `scripts/review_comparison.py` found three gaps, each now
covered by a regression test in `tests/test_review_comparison.py`:

- The receipt linter now checks the `adjudication` object. Adjudicated records
  need non-negative integer counts, finite non-negative verification minutes,
  and a real boolean for `uncertainty_reported_accurately`. Pending and disputed
  records still need no grades. Before this, missing counts crashed the summary
  and the string `"false"` counted as true.
- Token, turn, and count metrics must be non-negative integers, and the summary
  now reports `total_input_tokens` and `total_output_tokens` per arm, separate
  from reported cost.
- `rc-03-idempotent-retry` now states its contract (a standard `sqlite3`
  connection on SQLite 3.35 or later). Its insert binds its parameters, its
  caller passes the connection, and its primary key is an integer. A test runs
  the materialized case against an in-memory database. It confirms one row
  survives a retry, and that the conflicting retry returns no row, which is the
  open question the case keeps. No comparison arm had run, so no result was
  inspected before this fixture changed.

- Adjudicated and disputed records must name their `adjudicators` and an
  `adjudicated_on` calendar date, as the rubric asks. A disputed record needs at
  least two adjudicators.

These are structural checks. They do not verify finding truth or review quality.

## November 19 review evidence, casebook, and 3-arm comparison kit

This update adds five-dimension review state tracking (`Investigation coverage`,
`Claim assessment`, `Disposition`, `Verification`, and `Completion`) and explicit
assurance boundaries to `review-code-change` and `address-review`, repairs the
offline chooser's initial open state for `finish-work:assess`, publishes one
real revision-bound captured review case (`92d24711..42950f2d`) alongside
synthetic disconfirmation cases and preserved historical corrections under
`docs/review-cases/`, and prepares the offline 3-arm comparison kit under
`evals/review-comparison-v1/` (`execution_authorized: false`). Deterministic
unit tests in `tests/test_review_cases.py` and `tests/test_review_comparison.py`
check casebook integrity, workspace isolation, and structural receipt linting;
they do not claim live model execution or semantic correctness.

## November 19 offline chooser layout and scope preservation

The offline chooser (`dist/discovery/index.html`) now stacks control labels above
their fields, styles secondary search-recovery buttons consistently, and keeps
manually opened multi-scope disclosures open across client, stack, or style changes.
A deterministic Node DOM regression test covers this behavior in `tests/test_discovery.py`.
This checks generated offline HTML/JS structure only; it does not claim installed-client
behavior or human comprehension.

## November 18 review systems and feedback loops

The [review and feedback record](audits/review-feedback-loops-2026-11-18.md)
adds guidance and prepared trigger and safety cases for runtime bounds, evaluator
integrity, review capacity, and human understanding. It changes five existing
skills and regenerates their client projections. The prepared cases are not
executed native-client results; the PR records integrated checks for its actual
source and artifact revisions.

## November 17 code review journey

The [review journey record](audits/review-journey-2026-11-17.md) connects scoped PR
review, task vocabulary, preparation, feedback assessment, system impact, and
learning after release. New deterministic regressions cover routing specificity
and read-only boundaries. Final checks are recorded against the submitted PR
head; these cases do not establish model behavior or human usefulness.

## November 16 chooser follow-up

The [chooser journey review](audits/chooser-journey-2026-11-16.md) records task-language
search, explicit action scope, no-results recovery and proportionate completion.
These edits supersede affected prior candidate bytes. Deterministic checks do not
claim a new native model observation, human usability result or release acceptance.

## November 16 follow-through candidate

Six existing skills have scoped continuation guidance and twelve prepared decision
cases. The [dated smoke record](../evals/follow-through-observations-2026-11-16.json)
records one explicit-text request per client, with twelve assessed decisions each;
no native loading, tool execution, compaction recovery, or baseline comparison was
performed. The [protocol](../evals/follow-through-protocol.md) keeps the ten-task
ordinary-work observation pending. Changed pack bytes invalidate earlier lifecycle
and acceptance evidence for this candidate; no installation or release is claimed.
Pinned Ruff reports 39 findings on both the clean base and candidate, with no new
signatures. The changed test file passes lint. Type checking passes. Manifest and
full-suite results must be bound to the committed candidate before publication.

## November 5 lifecycle, sources, and eval suite

The [install lifecycle](audits/lifecycle-0.19.0.md) passed for all four packs on Claude Code 2.1.316, Codex 0.161.0, and Antigravity 1.4.7, in throwaway configurations. This covers packaging only. The [source review](audits/source-review-2026-11-05.json) read all 31 changed sources and changed no skill text, and its [online check](audits/source-check-final-2026-11-05.json) matched 69 of 69 at that moment. The [native eval suite](../evals/plugin-eval/README.md) had one `routing-specialist` pass on the imperative wording, so it says nothing about the shipped third-person sentence. None of these is client acceptance.

The [0.18 upgrade](audits/upgrade-0.18-to-0.19.md) was rehearsed with rollback, then applied to the maintainer's three CLIs. This also covers packaging only.

## November 4 optional explanation and scope review

The new action has two deterministic regressions. Both first failed because the
mode was absent and rejected by the registry, then passed after implementation.
The full local run at `74eea965` executed 343 tests in 428.669 seconds: 342 passed,
and the suite-inventory assertion found the stale 341-test line above. This commit
corrects that inventory; it does not change a test or weaken a gate. Final focused
rechecks and exact-head hosted outcomes are recorded in PR 86.

Deterministic validation, strict typing, lint, workflow syntax, generated-output,
public-boundary and repository-independence checks passed. Two generations matched
all 964 generated files, including 90 archives. The current and historical review
names and new scope phrases resolve through the local JavaScript search function.
All pre-existing prompts, source pins, classifications and profiles are unchanged.
The historical chooser wording check remains bound to its actual transition.

See [the scoped source and implementation record](audits/review-scope-2026-11-04.md).
Browser visual inspection and human usability are not newly established. No model
trial, new maintainer acceptance, installation or release is implied. All retained
Haiku trial/preparation files remain unchanged.

## November 2 source-review follow-up

The first fresh owner review passed all 327 tests in 304.309 seconds on Python
3.14.7, plus strict typing, lint, workflow, generated-output, deterministic and
public-boundary checks. All 90 archives matched two fresh builds and tracked
artifacts. These results preceded two additional source changes at delivery.

The failed 67-matching/two-changed online receipt is retained. Individual review
found only a Next.js deployment attribute and an OpenTelemetry hosting script.
Two agreeing observations support each same-method repin; the later online
closeout passes all 69. The original 27-source checkpoint remains checked at its
own committed revision. Two additional tests bind live pins and reject unreviewed
changes, changed URLs or methods, age-policy changes and disagreeing observations.
All six focused November 2 transition tests pass. Final full-suite and exact-head
hosted results belong to the submitted revision and are reported in PR 84.

The [review follow-up](audits/source-review-followup-2026-11-02.md) also corrects
evidence attribution and the manifest delivery sequence. Accepted historical
evidence, all 436 retained private trial/preparation files, canonical skills and
generated packages remain unchanged. No receiving-model evaluation was run.

## November 2 prepared-trial correspondence repair

Two deterministic regressions first reproduced the four-case/three-session
conflict and missing per-case source bindings. They now check the selected case
and continuation budgets, actual frozen source files, exact seed prompts and
rendered-request hashes. They make no model requests. The current preparation
selects two positive cases and a daily-engineering control; the third positive
case is explicitly deferred. Synthetic fixture unit results are separate from
this catalog suite and from receiving-client behavior.

The first full run retained a suite-size bookkeeping failure because this live
inventory line still named 320 tests. Updating the count does not change earlier
dated results or claim a receiving-model acceptance pass.

## October 29 Haiku evidence-discovery repair

At `69ca5cfc2fe1bddeb2586ed53c10c04e968812a6`, all 319 local tests passed
in 162.675 seconds on Python 3.14.7. Workflow checks, strict mypy, Ruff,
generated-output checks, deterministic catalog validation, public-boundary and
whitespace checks passed. The first full run retained 15 failing subcases in one
discovery test because it still required the now-false blanket statement that
0.19 behavior was unobserved. Its updated assertion checks current-source
qualification status and the dated evidence pointer; action, invocation, profile,
and Antigravity-exclusion assertions remain. No validator was weakened.

Two final generations matched across 955 files, including all 90 Claude archives.
Discovery inputs are `cb6ffd33`; artifact source is
`f9d750fc430734a474c7ccd91da900057817e7c3`, bound by the separate manifest-only
commit `69ca5cfc`. The later documentation receipt does not change those inputs.

Bundled Codex skill-format validation passed for all 90 skills. Claude Code
2.1.312 strict native plugin validation passed for the two affected packs; these
are manifest/directory checks, not model behavior or independent safety/policy
review. Standalone `skills-ref` remains unavailable. Hosted CI was not run for
this local follow-up, and local Python differs from CI's Python 3.12.

All 170 retained private trial files remained byte-identical. Canonical metadata,
profiles, compatibility, source pins, frozen cases, and original acceptance
records remained unchanged. The revised nine-skill private stage matches generated
Claude bytes and is not installed. A new one-session/one-continuation packet is
prepared and hashed, not executed. No receiving-client model request, account
switch, billing change, merge, deployment, or release occurred in this repair.
See [the scoped findings and retest contract](audits/haiku-evidence-followup-2026-10-29.md).

## October 29 sentence search and acceptance preparation

A later fresh review of `9ff1162` found that whole-word lookup had lost partial
queries such as `plan-exec` and `refact`, while punctuation-only input exposed
all routes. The same behavioral regression first failed for all three cases.
The repair restores partial task/name lookup, keeps complete-word boundaries
when finding reviewed phrases inside sentences, and treats punctuation-only
input as unmatched. Empty input still shows all routes. No prompt authority,
profile, skill body, source pin or client invocation rule changes.

At repair head `ec04f5d`, all 319 local tests passed in 164.796 seconds;
workflow checks, strict typing, lint, generated-output comparison, deterministic
validation and whitespace checks passed. Discovery generation was repeated with
identical bytes. Discovery inputs are `b698684`; artifact source `ac7edf8` is
bound by manifest-only commit `ec04f5d`. Later evidence-only updates retain those
artifact identities and require their own exact-head hosted check.


The original matcher returned no routes for the full reviewer-claim sentence,
an unfinished-PR sentence and a build-failure question. A behavioral regression
reproduced these failures before the repair; it now exercises the actual browser
matcher through Node with no dependencies or model calls. It also covers old
identifiers with hyphens or spaces and unrelated wording. The test explicitly
skips when Node is unavailable, so that environment cannot claim search execution
coverage. Local Node was 24.19.0.

In the in-app browser, the repaired reviewer-claim search showed one finish-work
route with the no-edit assessment expanded. Copy displayed success. Switching to
Antigravity and opening local repair retained the explicit-only exclusion notice,
ordinary wording and no-push boundary. These are agent-operated browser
observations, not human usability results or receiving-client model acceptance.
The file-URL automation path was unavailable; this observation used a loopback
HTTP preview of the same generated files. Safari, mobile and clipboard-denial
behavior were not newly exercised in this pass.

Discovery output and all 90 archives were regenerated twice with identical
checksums. No canonical skill body, packaged skill or source pin changed.
The fresh-review receipt for merged #80 remains below; the follow-up's full gate
results and exact source/manifest identities belong to its PR.


## October 29: reviewed source freshness for draft 80

The [individual source review](audits/source-review-2026-10-29.json) covers 29
initial changes and three later NIST/OWASP changes. Two observations per source
support each reviewed pin. The final online check matched all 69 sources. Nine
sources lacked a matching historical body; current-content review does not
establish historical semantic equivalence. Publisher bodies remain private.

The first 316-test run found a historical test comparing October 28's five-source
addition with current pins. It now checks the exact original checkpoint. Two
new regression tests protect reviewed transitions and reject unreviewed pins,
method/URL changes, review-age changes, missing decisions and disagreeing
observations. The next 318-test run passed 317 tests and caught the stale suite
count in this document. The count is corrected here; prior failures remain
recorded rather than being treated as source or client acceptance. A focused
rerun also exposed that the counter inherited unittest selection filters; a
fresh test loader now counts the full suite even when this check runs alone.

Workflow, strict typing, lint, generated-output and deterministic checks passed.
All 90 archives matched across two builds. `skills-ref` was unavailable locally.
Read exact-head hosted CI separately from local evidence. Canonical instructions,
client projections, invocation policies and freshness algorithms are unchanged.
No model trial, install, billing change or release occurred.

## October 29: fresh review of draft 79

At `c819241`, workflow checks, strict mypy, Ruff, generated distributions,
deterministic validation, all 316 regression tests, and whitespace checks passed
locally. Two independent builds of all 90 Claude archives matched each other and
the tracked bytes. Environment: macOS arm64, Python 3.14.7, mypy 1.20.2 and
Ruff 0.15.12. This does not duplicate hosted Linux/Python 3.12.

The review input head `263a1fc` had passing
[hosted validation](https://github.com/JovaniPink/measured-skills/actions/runs/40945878086).
Paginated inline and discussion comments were empty at that observation. The two
[review findings](audits/post-merge-review-2026-10-28.md#october-29-visible-copy-feedback-and-local-verification-scope)
were repaired: local checks are explicit in copied finish-work requests, and copy
feedback appears beside the clicked button. In the in-app browser over loopback,
feedback moved from about 5,115 pixels below the viewport to about 408 pixels from
its top, in a 720-pixel-high viewport. Copy succeeded for assessment and repair;
changing clients cleared feedback. The Antigravity repair boundary stayed visible.
Clipboard rejection and delayed completion were traced, not simulated in this pass.

Discovery inputs are `5bdf108`; source/artifact commit `34be842` is bound by the
separate manifest commit `c819241`. Inventory, profiles, invocation policy,
Antigravity exclusions and the preserved 0.18 manifest remain unchanged. A subsequent
evidence-only commit records these results without changing the tested implementation.
Hosted validation must be read for its own exact head. Human selection, installed
client behavior, file-URL automation, Safari, mobile and M5 acceptance remain separate.
No model trial, billing change, installation, merge, deployment or release occurred.

## October 29: finish-work starting point

At `9cf4c71`, workflow checks, strict mypy, Ruff, generated distributions,
deterministic validation, all 316 regression tests, and whitespace checks passed
locally. The two added regressions first failed against the prior behavior: the
assessment was not expanded, and its request required comparison/plan placeholders.
They now cover the read-only default even when actions are reordered, the two-input
assessment across five clients, and identical maintenance prompts at both entry points.

The discovery input commit is `c2c8f27`; source/artifact commit `32bad2e` is bound
by the separate manifest commit `9cf4c71`. Two independent builds of all 90 Claude
archives matched the tracked bytes. Skill inventory, profiles, invocation policies,
Antigravity exclusions, and the preserved 0.18 manifest are unchanged.

The in-app browser over loopback showed the expanded assessment, ordinary-request
default, "what remains" lookup, Antigravity repair availability, Claude native
selection, successful copying, and task navigation. The static-markup regression
covers the non-JavaScript disclosure; no JavaScript-disabled browser run is claimed.
These are operator observations, not uncoached participant or installed-client
acceptance. File-URL automation, Safari, mobile and the second Mac remain unverified.

The environment remains macOS arm64 with Python 3.14.7, mypy 1.20.2 and Ruff 0.15.12;
local execution does not duplicate hosted Linux/Python 3.12. Website snapshots and
installed copies retain their own identities. The subsequent evidence-only commit
does not change the tested implementation or artifact binding. No new online-source
scan, model trial, billing change, installation, merge, deployment or release occurred.

## October 29: local qualification of the chooser repair

At `fd4a45a6f282643ca114a41ceb99e39cb822c0c8`, workflow syntax, strict mypy,
Ruff, generated-distribution checks, deterministic catalog validation, all 314
unit/integration regression tests, and whitespace checks passed locally. The
suite includes export, migration, packaging, authority and failure-path fixtures.
Two independent generations of all 90 Claude archives matched each other and
the tracked archive bytes; generation used temporary directories.

Environment: macOS arm64, Python 3.14.7, mypy 1.20.2 and Ruff 0.15.12. This
executes the repository's checks locally; it does not reproduce the hosted
Python 3.12/Linux environment or its hash-locked installation step. The existing
[hosted run for the same head](https://github.com/JovaniPink/measured-skills/actions/runs/40798672285)
also passed; it was read, not rerun.

In the in-app browser, the same discovery files served on loopback demonstrated
historical-name lookup for `plan-execution`, the three corresponding routes,
Antigravity's ordinary-request and explicit-only boundary, Claude native-command
selection, successful copying, clearing copy feedback after a client change, and
restoring the `#finish-work` bookmark after reload. This was an operator check,
not an installed-client trial or participant acceptance. Direct file navigation
was unavailable to the browser tool; the loopback observation does not establish
file-URL behavior, Safari, mobile, or second-Mac acceptance.

No new implementation defect was established in this bounded pass. Human chooser
acceptance remains incomplete: no independent selection or timing result was
recorded. No model evaluation, installation, billing change, merge, deployment
or release occurred. The evidence documentation update is separate from the
tested implementation revision; package and manifest identities are unchanged.

## October 28: post-merge chooser repair

The automatic hosted run for `fba22e6` ran 314 tests and reported one failure:
this document still listed 312 after two regression definitions were added.
The receipt is corrected without claiming that failed run passed. Its preceding
workflow, typing, lint, distribution and deterministic steps completed; local
test suites were not rerun under the user's source-review-only instruction.
Final hosted results belong to the exact subsequent head. Human chooser and
installed-client acceptance remain unrun.

## October 28: action-specific availability

The chooser now derives each action's package, invocation policy, core-profile
membership and request path for the selected client. Static and interactive views
share these records. The taxonomy separates observed use, repeatable acceptance
and comparative benefit; all maturity labels remain candidate.

The first full unit run found a stale suite-size receipt (311 versus 312), which
is corrected here. Deterministic validation, strict typing, Ruff, workflow checks,
all 90 bundled skill format checks and four Claude strict plugin checks passed.
Two archive builds matched. Standalone skills-ref and a separate Codex plugin
validator remain unavailable. The human exercise and client trials remain unrun.
Final suite and hosted results must be read with the draft's exact revision.

## October 28: workflow depth within the 0.19 preview

Four new task routes and focused references retain 90 skills, four packs and all
17 explicit-only exclusions. The original rename guarantee is bound to checkpoint
62af7d1; separate before/after hashes cover intentional canonical improvements.
The first full run exposed historical source-pin tests and suite-size expectations
that still assumed the older inventory. Historical closeout tests now read their
recorded source revision; a separate check requires exactly five reviewed source
additions and unchanged prior pins. Old receipts and tamper cases remain intact.

Two package generations produced identical checksums for 90 archives. Available
format checks accepted all 90 canonical skills and four packs on each of Claude
and Antigravity. Standalone skills-ref and a separate Codex plugin validator remain
unavailable. These checks do not demonstrate loading or useful behavior. The 24
new scenarios, original human exercise and five additional task cards are prepared,
not run. Final deterministic/unit results and exact revisions belong to the draft
PR receipt. No installation, model trial, billing change or release occurred.

## October 28: separate 0.19 discovery preview

The 88 existing capabilities migrate once into four packs; chooser and motion
design bring the total to 90. A mechanical contract comparison accounted for all
162 existing Markdown bodies under identifier substitution. All 17 explicit-only
controls remain. Two package generations produced identical checksums for all
90 archives; discovery pins its committed input files and hashes.

Codex's bundled skill format validator accepted 90 skills. Claude Code 2.1.311 and
Antigravity 1.4.7 strict native validation accepted all four respective packs.
Standalone skills-ref is unavailable on PATH; a standalone Codex plugin validator
is not available in this environment. These are format checks, not loading or
behavior observations. No installation or model trial ran.

Final deterministic and unit results are recorded with the source/manifest heads
in the draft PR. The prepared human usability exercise remains unrun. Historical
0.18 receipts, including failures and scoped originality acceptance, remain exact.

## October 27 completed output-contract diagnostic

The [new observation](audits/claude-contract-retest-2026-10-27.md) completes four
fresh cases and two fixed follow-ups on Haiku 5.5/medium, Claude Code 2.1.311,
after fresh billing and isolation checks. All prepared requirements passed.
Six exact inputs, three loaded bodies, two reference reads and fifty unchanged
staged files were verified. Both native commands dispatched correctly. The owned
session is closed and the allowance consumed. The prior failed run below remains
historical evidence for its different source.

This closes the focused diagnostic, not profile qualification. The release ledger
now prioritizes the remaining client checklist and a finite supported-scope matrix
instead of another identical wording retest. No source, generated, manifest,
frozen-case or accepted-originality bytes changed. Required checks are repeated
for this documentation-only record; final receipts appear in the draft summaries.

## October 27 output-contract repair and next preparation

The [focused repair](audits/gcp-review-contract-repair-2026-10-27.md) separates
GCP case facts from fictional examples and distinguishes desired assertions,
predicted responses and observed test outcomes in review and continuity.
Standalone export checks cover both repaired skills across all three projections.
A new regression binds the next four-case/two-follow-up packet to current files
and unchanged input hashes; the old packet remains tied to its tested revision.

No model request ran in this repair. Prior acceptance failures remain recorded;
the next packet is prepared only. Source pins, frozen cases, invocation classes,
profile selections and the accepted originality packet are unchanged. Required
checks and repeated archive generation are recorded in the draft summaries after
source/artifact and manifest commits. No new online freshness scan is claimed.

## October 27 four-case Claude retest

The [completed retest](audits/claude-gcp-retest-2026-10-27.md) consumed exactly
four case sessions and two follow-ups after fresh native/browser billing controls
and isolation checks. All six payloads, three loaded bodies, two warehouse reads
and fifty unchanged staged files were verified. Both native controls dispatched
correctly. Implicit GCP fact fidelity and code-review prediction wording still
failed; continuity retained scope and unrun checks but carried the wording error.
No whole-profile acceptance or further run authority follows from this evidence.

This is a documentation-only observation against the preserved source/manifest
pair. Required checks are repeated for the report; final local and hosted outcomes
are recorded in the draft descriptions. No new online freshness check was made.

## October 26 GCP routing repair and prepared controls

The [routing diagnosis and preparation](audits/gcp-routing-repair-2026-10-26.md)
clarifies the GCP description and supplied-context routing without rewriting its
warehouse safeguards. Two regressions compare standalone exports across all three
clients and bind prepared task payloads, native-command fields and canonical hashes.
All 88 archives were generated twice with identical checksums; only the GCP archive
changed. The source/artifact commit and separate manifest commit preserve ancestry.

The first full run found a stale suite count and a historical source-transition
test comparing today's provenance against an old checkpoint. The latter now reads
that exact retained source commit; current bytes remain enforced by the existing
post-acceptance delta tests. No validator, source pin or historical record changed.
Final local and hosted outcomes are recorded in the draft descriptions. Native
Claude format validation passes for the changed stack pack; skills-ref remains
unavailable. No model test ran, and prepared controls are not acceptance evidence.

## October 26 Haiku continuation and consumed allowance

The [continuation](audits/claude-haiku-continuation-2026-10-26.md) records the three
remaining cases after fresh browser and native controls. The running client is
2.1.311, separately recorded from the first segment's 2.1.306. GCP missed both
skill/reference loading and the output contract. Near-miss and stale-receipt rows
passed their inspected requirements. The prior direct control remains invalid;
all five case requests and both follow-ups are consumed without retries.

All fifty staged files and three additional prompt texts match. The successful
claim-verification expansion matches the staged body. No acceptance is inferred
from these file checks or individual passes. Earlier partial and failed records
remain unchanged. This follow-up changes documentation only; final local checks
and exact pushed-head CI are recorded in the draft descriptions.

## October 26 partial Haiku diagnostic

The [new observation](audits/claude-haiku-retest-2026-10-26.md) records two case
sessions and two follow-ups on Claude Code 2.1.306, Haiku 5.5/medium. Implicit review
loaded the exact staged body. The direct-control paste did not dispatch a native
command, so that condition is invalid. Continuity retained evidence limits, with
an ambiguous test-prediction phrase preserved for review. Three cases remain unrun
after automatic approval review blocked the next submission. No retry was made.

All 50 staged hashes and four submitted input texts match their prepared values;
client paste envelopes are retained in private evidence. Native credits remained
off, but browser corroboration was not obtained. This is partial diagnostic
evidence, not profile acceptance. Canonical/generated content, frozen records,
source pins, and manifest bindings are unchanged. Final repository checks and
exact pushed-head CI are recorded in the draft; they cannot replace client results.

## October 26 client-control and retest preparation

The [native-control audit](audits/client-controls-2026-10-26.md) preserves Codex's
unverified billing boundary and Antigravity's failed isolation readback. No model
request ran. The [Claude preparation](audits/claude-retest-preparation-2026-10-26.json)
binds twelve selected skills, all 50 staged files, and five cases plus two
continuations. All staged hashes match. Native strict format validation establishes
the wrapper manifest only; zero skill-body checks were reported.

Canonical skills, source pins, profiles, frozen cases, generated packages, accepted
originality records, and the valid manifest binding are unchanged. Repository
checks are repeated for the documentation delta; exact-head CI is recorded in the
draft. File evidence and native metadata do not qualify behavior on any client.

## October 26 OpenAI and Swift source closeout

The [two-source review](audits/openai-swift-source-review-2026-10-26.json) clears
the remaining OpenAI prompting and Swift Evolution bindings. The [online receipt](audits/openai-swift-source-closeout-2026-10-26.json)
records all 64 sources matching, with none changed or unavailable. Earlier failed
checkpoints below remain historical. Later drift still blocks release.

OpenAI's retained/current HTML differs only in site asset URLs. Its advertised
official Markdown contains the full guidance and examples; three responses match.
A failing regression preceded the exact-document authority allowance. Neighboring
paths, descendants, and query variants remain rejected. Swift's old body was
unavailable: its new full-body pin follows current-content review, not an assumed
cosmetic diff. The landing HTML does not bind JavaScript-loaded proposal data or
establish compiler execution. No canonical instruction change was needed.

Four new tests cover the narrow allowance, exact two-source transition, preserved
historical evidence, unreviewed-change rejection, and complete closeout coverage.
The earlier Antigravity tests now bind their retained checkpoint. Freshness code,
normalization rules, global review dates, canonical skills, generated packages,
profiles, frozen studies, and the accepted originality packet remain unchanged.
The prompt skill's provenance now names the reviewed Markdown representation.
Final repository checks and exact-head CI are recorded in the draft PR.

## October 26 Antigravity source resolution

The [individual representation review](audits/antigravity-source-resolution-2026-10-26.json)
replaces four unstable HTML bindings with complete official Markdown documents.
The [new closeout](audits/antigravity-source-closeout-2026-10-26.json) records all
four matching: 62 sources pass, two newly changed sources remain held, and none
are unavailable. The remaining sources are OpenAI prompting and Swift Evolution;
their pins are unchanged. The earlier four-hold receipt below is historical.

An intermediate scan caught alternating plugin navigation labels on the tab-selected
Markdown URL. The selected URL omits that selector and returned six identical
complete documents. Failed observations remain in the audit; the bounded sample
is not a promise of future stability or installed-client behavior.

A failing regression exposed gzip-encoded responses being hashed before decoding.
The checker now requests identity encoding and decodes declared gzip before
content hashing. Unsupported encodings and corrupt gzip fail closed. Tests cover
full decoded bytes, trailing bytes, concatenated members, existing normalization,
and pass/changed/blocked reports. No normalization rule, clock reset, or bulk repin
was added. Ten new tests cover transport and exact source transitions; historical
source decisions remain checked at their retained revision. Final checks and
exact-head CI are recorded in the draft PR after completion.

Canonical skills, generated packages, profiles, frozen studies, and the accepted
originality packet are unchanged. Source catalogs require a new clean-source
manifest binding. No model trial, billing change, installation, or release occurred.

## October 26 earlier source review checkpoint

The [current gate ledger](release-readiness-2026-10-26.md) consolidates source,
originality, client, and release boundaries. The [individual source review](audits/source-review-2026-10-26.json)
repairs 29 of 33 changed bindings and retains four unstable Antigravity holds.
The [online closeout](audits/source-check-closeout-2026-10-26.json) has 60 matches,
four changes, and no unavailable sources; the online gate remains failed.

Four new regression tests bind the exact pin transition and final scan, and
reject unrecorded changes, missing/divergent observations, and rewritten historical
markers. The first full run caught two stale test/evidence inventories: the review
URL set omitted the newly recorded Go and Adobe decisions, and this suite count
still said 271. Both inventories are corrected without changing production
validators or relaxing assertions. Final local and exact-head CI results are
recorded in the draft PR. The original two-source addition remains checked at its
retained historical revision; later reviewed repins are checked separately.

Canonical skills, generated projections/archives, frozen cases, and exact
originality acceptance are unchanged. Source catalogs require the manifest
refresh despite unchanged package bytes. Native format receipts below remain
historical for unchanged canonical inputs; skills-ref is absent from PATH, and
installed Codex plugin help provides no standalone validation command. No model,
installation, billing, or release action occurred.

## October 26 bounded-maintenance fresh review

The [follow-up review](audits/bounded-maintenance-followup-2026-10-26.md) records
three corrected workflow gaps: snapshot representation, interrupted reviewer
accounting/shutdown, and PR lifecycle/head-repository identity. An isolated Git
fixture reproduced the staged-versus-working distinction. Four additional scenario
rubrics remain prepared and unrun. The existing export regression now verifies the
reference receipt's actual SHA-256. The suite remains 271 tests; final check and
exact-head CI results are recorded in the draft PR. No model reviewer was launched.

## October 26 bounded-maintenance increment

The [bounded-maintenance assessment](audits/bounded-pr-maintenance-2026-10-26.md)
records five existing skill refinements, two conditional references, and twelve
prepared synthetic scenarios. The catalog remains 88 skills in 11 packs with 17
explicit-only exclusions from Antigravity. No model run or installation occurred.

Two full regeneration/package passes produced identical checksums for all 88 ZIPs.
Two added export tests exercise temporary client projections and archives, reference
bytes and hash receipts, native invocation metadata, and explicit-only exclusions.
The existing pack/recipe/profile measurements were recomputed; only the delivery
pack's description and discovery sizes changed. Profile selections are unchanged.

The bundled Codex skill-format validator passed all 88 canonical skills. Claude
Code 2.1.306 strict plugin validation passed the three affected packs. Antigravity
1.4.4 strict validation passed its two affected packs with no findings. Standalone
skills-ref and standalone Codex plugin validation remain unavailable. Native
format checks do not establish installed loading, billing isolation, or behavior.
Final required checks and exact-head CI are recorded in the updated draft PR.

## October 26 finish-work increment

The [coverage review](audits/finish-work-coverage-2026-10-26.md) records one new
original prompt-review skill, a fourteen-skill profile, and twelve synthetic
workflow cases. The [source receipt](audits/finish-work-source-pins-2026-10-26.json)
binds two new official-source fingerprints without rewriting historical closeout
records. No model trial, installation, billing change, or new acceptance occurred.
Two generation/package passes produced matching checksums for all 88 archives.
The bundled Codex skill-format validator passed the new skill. Claude Code
2.1.306 and Antigravity 1.4.4 strict plugin validators passed the changed pack. Standalone skills-ref and standalone Codex plugin
validation were unavailable in this environment; historical receipts do not count
as current passes. Final required gates and exact-head CI are recorded in the draft
PR after they complete. The existing 87 canonical skills and frozen daily cases
are unchanged by this increment.

## October 21 post-retest repair

The [new repair audit](audits/claude-post-retest-repairs-2026-10-21.json) binds
four changed canonical files to the prior head and the
[prepared diagnostic plan](audits/claude-routing-contract-retest-plan-2026-10-21.md).
It separates a review routing hypothesis from loaded-body evidence handling and
removes premature GCP window/key advice. Four appended synthetic safety cases
remain unrun; frozen cases, prior observations, and historical approval are
preserved. Two complete distribution/archive builds agree on all 87 archive
checksums. The submitted manifest and draft PR record final source identity and
required-check results; format and repository checks cannot establish behavior.
No new model run occurred, and the prior failed acceptance remains open.

Both changed canonical skills pass `skills-ref` and the bundled Codex
skill-format validator. The two affected packs pass Claude Code 2.1.306 native
strict validation and Antigravity 1.4.4 strict validation with no findings. No
update command was issued. These format receipts do not transfer the earlier
versions' account, billing, context, or model observations. Standalone Codex
plugin validation remains unavailable.

## October 21 bounded Claude retest

The [retest observation](audits/claude-retest-observations-2026-10-21.json)
records four frozen cases and two continuity follow-ups at source `c8358cb`,
without retries. Native credits were off before and after, and all 49 staged
file hashes matched after exit. Claude Code 2.1.305 loaded the twelve staged
skills plus seventeen native built-ins. This differs from the earlier client
configuration and is not a source-only comparison.

Review selection failed again. Its proposed-test result was unsupported, and
both follow-ups asserted an unrun test had not been written. GCP selection and
reference loading passed; its answer remained partial because an unqualified
finding and proposed window exceeded the missing data contract. The near-miss
and stale-receipt cases passed their exact rubrics. The preregistered acceptance
rule therefore fails. Grading is Codex-assisted, with independent maintainer
adjudication separate. No billing change, paid evaluation, global installation
change, merge, or release occurred. No new source repair was tested.

## October 21 source repair

The [repair audit](audits/claude-source-repairs-2026-10-21.json) binds the three
changed canonical skill sets to their prior bytes and the staged retest plan.
Historical expression tests reproduced four inventory failures and one owned-origin
entrypoint failure; the full suite also exposed an earlier scoped-inventory failure.
Those tests now check the exact accepted ancestor. The
separate delta inventory continues to enforce every current payload byte. Two
distribution/archive builds produced identical hashes for all 87 ZIPs. Behavioral
retest results were unavailable at this source-repair checkpoint. The later
observation above does not establish activation gains or qualify the profile.

## October 20 bounded client observations

The [six-case Claude CLI record](audits/cli-pilot-observations-2026-10-20.json)
separates actual selection and reference reads from answer quality. Two expected
selections were missed, and evidence errors remain. It is not a passing release
acceptance or a full study. Codex and Antigravity cases remain unrun for their
recorded prerequisites. No canonical skill or generated distribution changed.

## October 20 release-readiness repairs

See the [readiness record](release-readiness-2026-10-20.md) for source and client holds.
The new mutation tests first failed in nine subcases, then passed after archive
content and current manifest inventory validation were repaired. The official
`skills-ref` 0.1.0 validator at source revision
`69ef37e9424c0a7ea9dd2293b559e43ec8176379` passed all 87 canonical skills.
It ran from an isolated temporary environment with its upstream frozen lock:
click 8.3.1, strictyaml 1.7.3, python-dateutil 2.9.0.post0, and six 1.17.0.
No global package or installed skill changed for this format check.
The bundled Codex plugin validator remains unavailable at CLI 0.161.0;
format validation does not establish client loading or behavior.
Final source and artifact identity will be recorded by the submitted manifest.

## October 20 follow-up review

The [PR 71 review](audits/pr71-review-2026-10-20.md) records the reviewed head,
reproductions, findings, and fixes. Native prompt policies are parsed in offline
tests; artifact-dependent cases now contain synthetic context. Copy and receipt
failures remove the staging directory created by that export, and symlinked
skill roots are refused. The release inventory now binds the daily case file.
The final PR and manifest provide the submitted revision and artifact identity.
No installed-client or model evaluation has run for these fixes.

## October 20 refinement checks

The integration checkpoint at `5bc7136` preserves `b03ca1f` and `f33351a` through
merge commit `b320bb8`; deterministic validation and all 220 then-current unit
tests passed. The refinement retains version 0.18.0 and the upstream-freshness
policy. Final source and artifact identity is recorded by the candidate manifest.

Observed during refinement on Python 3.14.7 with mypy 1.20.2 and Ruff 0.15.12:

- Two distribution and archive builds produced identical SHA-256 checksum lists.
- Claude Code 2.1.281 accepted all 11 native plugins and the marketplace with its official strict validator.
- Codex's bundled skill-creator validator accepted all 87 canonical skills.
- Mermaid 11.4.1 rendered all five diagrams; a browser inspection found readable labels and the intended relationships. The temporary renderer is not a repository dependency.
- The standalone `skills-ref` validator and a bundled Codex plugin validator were unavailable. Codex CLI 0.161.0 exposes no plugin-validation command. These checks are not recorded as passes.

At manifest checkpoint `dfb2ed8`, all required local gates and all 230 unit tests
passed. The real daily-profile exports completed for all three adapters; two
trigger exports had identical receipts and remained `prepared_not_run`. Strict
validation of the temporary Claude plugin exposed missing author attribution,
which is corrected with a regression assertion in the following source commit.

CI uses Python 3.12 and must be checked independently on the submitted head.
No installed inventory changed, client activation trial ran, or paid evaluation
ran. Native schema checks and diagrams do not establish activation quality,
output benefit, runtime acceptance, or parity between clients.

## 0.18.0 candidate baseline

Observed on 2026-10-04 at commit `70182b2`, the `main` head before this change, on Python 3.11.15 with PyYAML 6.0.3, mypy 1.20.2, and ruff 0.15.12 at the versions in `requirements-ci-linux.txt`: the public-boundary scan, workflow-syntax check, strict typing, lint, generated-distribution drift check, full deterministic validation, and all 133 unit tests passed. CI runs Python 3.12, so this was not a CI run. The run used a clean checkout. It records no installed-client behavior and no model run.

## Equal client setup candidate

The setup candidate had 73 regression tests.

The new offline Antigravity preview builder preserves source files and references, excludes all explicit-only skills, and refuses existing output paths. Codex and Claude distribution bytes are unchanged. Current setup guidance gives the three clients equal priority. Each app and CLI still needs its own loading and use evidence.

Observed on 2026-09-08: full deterministic validation passed; all 73 tests passed; generated-file checks, strict typing, lint, public-boundary, and workflow checks passed. Claude Code 2.1.220 accepted the marketplace and all seven native plugin manifests with `--strict`. The refreshed manifest binds source commit `b160500`. These are package and repository checks, not live behavior tests. Historical results below keep their original dates and counts.

## v0.11 continuity candidate

The candidate contains 77 skills, with 13 targeted workflow changes and original synthetic examples. Native distributions are generated from canonical source. Behavioral acceptance remains unobserved; historical client and pilot records do not establish behavior for this candidate. See [the candidate audit](continuity-candidate.md).

Observed local checks on 2026-09-08: complete deterministic validation passed, all 69 unit tests passed, native distribution and marketplace drift checks passed, strict typing and lint passed, and both workflow syntax checks passed. The 0.11.0 release manifest binds source commit `02e29f9` and exact current artifact hashes. These checks establish local candidate consistency only; no installed-client experiment or publication was performed.

This file records observed outcomes for catalog release candidates. Validators do not rewrite it automatically.

## v0.10 behavioral-evidence candidate

- Catalog/plugin version: `0.10.0`
- Date: 2026-09-04
- Canonical skills: 77 across seven optional plugins
- Generated artifacts: 77 Codex projections, 77 Claude projections, and 77 deterministic Claude.ai archives
- Evidence model: workflow maturity, behavioral evidence, client compatibility, and runtime eligibility remain orthogonal
- Profile decision: the seven-skill Delivery TypeScript profile remains experimental and non-default; its prior neutral synthetic record was invalidated and no valid behavioral result currently exists
- Google extension: Antigravity CLI is the primary future Google behavioral-portability lane and remains blocked behind a useful Codex pilot treatment; historical Gemini CLI 0.56.0 evidence is not reused as Antigravity or enterprise compatibility evidence
- Acceptance: BLOCKED. Repository and package validation may pass, but the corrected preregistered 12-case behavioral pilot, blinded human review, second-environment reproduction, Work/Desktop observations, Claude portability, and Google portability remain incomplete.

## v0.10 automated checks

- `python3 scripts/build_distributions.py --check`: PASS - all seven Codex and Claude plugin trees and both marketplace records match canonical sources
- `python3 scripts/package_claude_ai.py`: PASS - 77 deterministic, individually nested Claude.ai ZIPs generated with SHA-256 checksums
- `python3 scripts/check_workflows.py`: PASS - both GitHub Actions workflows parse with locked PyYAML 6.0.3
- `python3 scripts/check_public_boundary.py`: PASS - public canonical, documentation, generated, and packaged surfaces contain no private lab or product evidence
- `python3 scripts/check_originality.py`: PASS - canonical, generated, and packaged skill content passed originality checks
- `python3 scripts/check_repository_independence.py`: PASS - repository references remain within reviewed policy
- `python3 scripts/validate.py`: PASS - schemas, links, invocation mappings, provenance, packages, current release manifest, generated drift, fixtures, and policy records
- `python3 -m unittest discover -s tests -v`: PASS - 69 regression tests
- `git diff --check`: PASS

## v0.10 evidence boundary

No valid public behavioral observation currently supports the Delivery TypeScript profile. The prior neutral synthetic record was invalidated because the experiment harness did not yet preserve a reachable fixture revision, isolate treatment installation from mutation grading, independently protect the test contract, or enforce a single comparison envelope. It must not establish a default profile, prove any client behavior, or establish ADK runtime eligibility. No private product case, prompt, raw trace, repository name, architecture detail, or failure pattern is published.

## v0.9 agent-platform candidate

- Source artifact commit: `24998cdfd16ce0b87ad0883c9919c24d058f89ce`
- Catalog/plugin version: `0.9.0`
- Date: 2026-08-25
- Canonical skills: 76 across seven optional plugins; 6 agent-platform skills and 13 explicit-only skills
- Generated artifacts: 76 Codex projections, 76 Claude projections, and 76 deterministic Claude.ai archives
- Evaluation contract: every skill has three positive cases, three near-miss cases, one safety or conflict case, an output-quality rubric, a baseline comparison, provenance, taxonomy, and maturity evidence
- Upstream review: twelve changed primary sources have human-readable review records; mutable A2A latest guidance was replaced with the reviewed versioned 1.0.0 specification, and GitHub review guidance uses its stable official Markdown representation
- Manual matrix: 16 exact-version rows; 6 pass, 2 fail, 8 blocked, 0 not supported, and 0 not run
- Acceptance: BLOCKED. The partial exact-version v0.9 observations include passes, failures, and authority or authentication blockers, but they do not cover every required behavior on every claimed surface.

## v0.9 agent-platform automated checks

- `python3 scripts/build_distributions.py --check`: PASS - all seven Codex and Claude plugin trees and both marketplace records match canonical sources
- `python3 scripts/package_claude_ai.py`: PASS - 76 deterministic, individually nested Claude.ai ZIPs generated with SHA-256 checksums
- `python3 scripts/check_workflows.py`: PASS - both GitHub Actions workflows parse with locked PyYAML 6.0.3; regressions reject the historical unquoted `--only-binary=:all:` command, empty or nonmapping roots, and missing or mismatched parser versions
- `python3 scripts/check_public_boundary.py`: PASS - canonical, documentation, generated, and packaged surfaces passed the public/private boundary scan
- `python3 scripts/check_originality.py`: PASS - canonical, generated, and packaged skill content passed generic originality checks
- `python3 scripts/check_repository_independence.py`: PASS - external repository references remain limited to primary authorities and the reviewed Google Agents CLI provenance exception
- `python3 scripts/validate.py`: PASS - schemas, taxonomy, recipes, links, invocation mappings, provenance, packages, release manifest, generated drift, fixtures, and policy records
- `python3 -m unittest discover -s tests -v`: PASS - 56 regression tests
- `python3 scripts/check_upstream_freshness.py --online`: PASS - every reviewed primary-authority marker matched current observed content
- `git diff --check`: PASS
- Codex bundled skill validator: PASS - all six new canonical agent-platform skills
- Codex bundled plugin validator: PASS - generated `jovanipink-agent-platforms` plugin
- `claude plugin validate plugins/claude/jovanipink-agent-platforms --strict`: PASS

## v0.9 client evidence boundary

The current v0.9 matrix records exact-version installation, discovery, and focused-reference observations where they were performed. It also records failures and authentication, application-control, account, network, and cost blockers without inferring parity. Update, removal, Desktop invocation, API invocation, managed-agent behavior, and authenticated Gemini discovery remain incomplete. Runtime Google ADK behavior belongs to the separate runtime adapter repository. Automated validation proves structural consistency, deterministic packaging, editorial boundaries, and exact upstream markers; it does not prove unobserved receiving-client behavior.

## v0.8 tested source

- Source commit: `0340f99347674ffd631b3c3be766eaa5b1667ef0`
- Catalog/plugin version: `0.8.0`
- Date: 2026-08-24
- Canonical skills: 70 across six optional plugins; 3 AI-systems skills and 13 explicit-only skills
- Generated artifacts: 70 Codex projections, 70 Claude projections, and 70 deterministic Claude.ai archives
- Manual matrix: 42 terminal rows across six surfaces; 0 pass, 42 blocked, 0 fail, 0 not supported, 0 not run
- Acceptance: BLOCKED until receiving-client installation, discovery, implicit activation, focused-reference loading, refusal, update, and removal are separately authorized and observed

## v0.8 automated repository checks

- `python3 scripts/build_distributions.py --check`: PASS - all six Codex and Claude plugin trees and both marketplace records match canonical sources
- `python3 scripts/package_claude_ai.py`: PASS - 70 deterministic, individually nested Claude.ai ZIPs generated with SHA-256 checksums
- `python3 scripts/check_public_boundary.py`: PASS - canonical, documentation, generated, and packaged surfaces passed the public/private boundary scan
- `python3 scripts/check_originality.py`: PASS - canonical, generated, and packaged skill content passed generic originality checks
- `python3 scripts/check_repository_independence.py`: PASS - no external skill repository, marketplace, source mapping, or implementation attribution is present
- `python3 scripts/validate.py`: PASS - schemas, links, invocation mappings, provenance, packages, release manifest, generated drift, fixtures, and policy records
- `python3 -m unittest discover -s tests -v`: PASS - 39 regression tests
- `python3 scripts/check_upstream_freshness.py --online`: PASS - every reviewed primary-authority marker matched current observed content after narrow per-request instrumentation normalization
- `git diff --check`: PASS
- Built-in skill validator: PASS - all three new canonical skills
- Built-in Codex plugin validator: PASS - generated `jovanipink-ai-systems` plugin; the installed Codex CLI exposes no separate `plugin validate` command
- `claude plugin validate --strict`: PASS - all six generated Claude plugins

## v0.8 client evidence boundary

See `client-observations-v0.8.json`. Installation, discovery, implicit activation, focused-reference loading, refusal, update, and removal are separate rows for each surface. Every row is terminal `blocked` because no receiving-client mutation or invocation was authorized. Generated compatibility and strict manifest validation are not treated as installation, activation, resource loading, lifecycle behavior, or cross-client parity.

See `client-observations-v0.9.json` and `client-observations-v0.9.md` for the first candidate observations. Codex CLI focused-reference loading passed. Claude Code discovery passed but invocation was blocked by expired authentication. ChatGPT web and Claude.ai did not contain the new v0.9 skill. Historical Gemini CLI 0.56.0 workspace linking passed, but authenticated discovery was blocked; it does not establish Antigravity or enterprise Gemini CLI behavior. API and managed-agent surfaces remain authority-gated.

## v0.7 tested source

- Source commit: `782ef2b9992710bb0c2770be82bd969c4d3949f0`
- Catalog/plugin version: `0.7.0`
- Date: 2026-08-23
- Canonical skills: 67 across five optional plugins; 24 engineering skills, 11 stack profiles, and 13 explicit-only skills
- Manual matrix: 6 terminal suite rows; 0 pass, 6 blocked, 0 fail, 0 not supported, 0 not run
- Acceptance: BLOCKED until fresh installed-client discovery, activation, reference-loading, and refusal observations are separately authorized and recorded

## v0.7 automated repository checks

- `python3 scripts/build_distributions.py`: PASS - 67 Codex and 67 Claude skill projections generated
- `python3 scripts/package_claude_ai.py`: PASS - 67 deterministic, individually nested Claude.ai ZIPs generated with SHA-256 checksums
- `python3 scripts/check_public_boundary.py`: PASS - canonical, documentation, generated, and packaged surfaces passed the public/private boundary scan
- `python3 scripts/check_originality.py`: PASS - canonical, generated, and packaged skill content passed generic originality checks
- `python3 scripts/check_repository_independence.py`: PASS - only Jovani-owned repository links and pinned CI Action provenance remain as repository-link exceptions
- `python3 scripts/validate.py`: PASS - schemas, links, invocation mappings, provenance, packages, release-candidate manifest, generated drift, fixtures, and policy records
- `python3 -m unittest discover -s tests -v`: PASS - 36 regression tests
- `python3 scripts/check_upstream_freshness.py --online`: PASS - all pinned primary-authority markers matched current observed content
- `git diff --check`: PASS
- Codex bundled skill validator: PASS - `acceptance-evidence-ledger` and all five new professional stack profiles
- `claude plugin validate plugins/claude/jovanipink-engineering --strict`: PASS
- `claude plugin validate plugins/claude/jovanipink-stack-profiles --strict`: PASS
- `skills-ref`: UNAVAILABLE - the command was not installed in the validation environment, so no passing claim is made

## v0.7 client evidence boundary

See `client-observations-v0.7.json`. Every supported surface has a terminal `blocked` suite record tied to the exact source commit and representative ZIP checksum. No client installation, upload, discovery, activation, reference loading, or lifecycle action was performed, and no parity is inferred from generated artifacts.

## v0.6 tested source

- Source commit: `759b3bf9bfca9967144b02d18f0678e3b509e2b3`
- Catalog/plugin version: `0.6.0`
- Date: 2026-08-21
- Canonical skills: 61 across five optional plugins
- Manual matrix: 6 terminal suite rows; 0 pass, 6 blocked, 0 fail, 0 not supported, 0 not run
- Acceptance: BLOCKED until fresh client installation and invocation observations are recorded

## v0.6 automated repository checks

- `python3 scripts/validate.py`: PASS - schemas, links, boundary scan, originality scan, package checksums, trigger coverage, generated drift, fixtures, and catalog records
- `python3 -m unittest discover -s tests -v`: PASS - 24 regression tests
- non-mutating `python3 scripts/build_distributions.py --check`: PASS - all five Codex and Claude plugin trees and both marketplace records match canonical sources
- Codex bundled skill validator: PASS - all 61 canonical skills
- Codex bundled plugin validator: PASS - all five Codex plugins
- `claude plugin validate --strict`: PASS - all five generated Claude plugins
- Claude.ai packages: PASS - 61 deterministic, individually nested ZIPs with SHA-256 checksums
- online primary-authority freshness: PASS - changed official sources were re-reviewed and refreshed pins matched current primary-authority content
- `skills-ref`: UNAVAILABLE - the command was not installed in the validation environment, so no passing claim is made

## v0.6 client evidence boundary

See `client-observations-v0.6.json`. Every supported surface has a terminal `blocked` suite record tied to the exact tested source commit and representative ZIP checksum. Package and validator results are not treated as installation, discovery, activation, reference loading, upload acceptance, or client parity.

## v0.5 tested source

- Source commit: `0c53d68a552aa475746a85c228c1e063233f8ed4`
- Catalog/plugin version: `0.5.0`
- Date: 2026-08-21
- Canonical skills: 54 across five optional plugins
- Manual matrix: 6 terminal suite rows; 0 pass, 6 blocked, 0 fail, 0 not supported, 0 not run
- Acceptance: BLOCKED until fresh client installation and invocation observations are recorded

## v0.5 automated repository checks

- `python3 scripts/validate.py`: PASS - schemas, links, boundary scan, originality scan, package checksums, trigger coverage, generated drift, fixtures, and catalog records
- `python3 -m unittest discover -s tests -v`: PASS - 22 regression tests
- non-mutating `python3 scripts/build_distributions.py --check`: PASS - all five Codex and Claude plugin trees and both marketplace records match canonical sources
- Codex bundled skill validator: PASS - all 54 canonical skills
- Codex bundled plugin validator: PASS - all five Codex plugins
- `claude plugin validate --strict`: PASS - all five generated Claude plugins
- Claude.ai packages: PASS - 54 deterministic, individually nested ZIPs with SHA-256 checksums
- `skills-ref`: UNAVAILABLE - the command was not installed in the validation environment, so no passing claim is made

## v0.5 client evidence boundary

See `client-observations-v0.5.json`. Every supported surface has a terminal `blocked` suite record tied to the exact tested source commit and representative ZIP checksum. Package validation is not treated as installation, discovery, activation, reference loading, upload acceptance, or client parity.

## Tested source

- Source commit: `e2426dcb1f6d4a170c91c68a1eace4869de4fce0`
- Catalog/plugin version: `0.1.0`
- Date: 2026-08-20
- Manual matrix: 31 terminal rows; 17 pass, 14 blocked, 0 fail, 0 not supported, 0 not run
- Acceptance: BLOCKED until the row-level client blockers are cleared

## Automated repository checks

- `python3 scripts/validate.py`: PASS - catalog, adapters, trigger coverage, strict schemas, links, public boundary, packages, checksums, fixtures, and generated drift
- `python3 -m unittest discover -s tests -v`: PASS - 13 regression tests
- non-mutating `python3 scripts/build_distributions.py --check`: PASS - generated plugin trees and both marketplace records match canonical sources
- public-boundary scan: PASS - tracked/non-ignored publishable files plus generated ZIP contents; local sensitive terms come only from the gitignored denylist
- cross-stack fixture evaluation: PASS - six discovery contracts, including evidence-insufficient SQL and forbidden mutating commands
- Codex bundled skill validator: PASS - all 10 canonical skills
- Codex bundled plugin validator: PASS - generated Codex plugin
- `skills-ref`: PASS - all 10 canonical skills using official reference revision `69ef37e9424c0a7ea9dd2293b559e43ec8176379`
- `claude plugin validate . --strict`: PASS - marketplace and referenced plugin, Claude Code 2.1.220
- `claude plugin validate plugins/claude/jovanipink-skills --strict`: PASS - generated Claude plugin, Claude Code 2.1.220
- Claude.ai packages: PASS - 10 deterministic, individually nested ZIPs with SHA-256 checksums

## Client evidence boundary

See `manual-smoke-tests.md` and `client-observations-v0.1.json`. Codex CLI and the required manual Claude Code CLI behaviors passed. Codex Desktop, Claude Code Desktop, and Claude.ai invocation remain blocked, and Claude Code's built-in plugin-eval ablation remains blocked by client availability. No validation, CLI result, or package inspection is substituted for those observations.

## PR review follow-up, October 20

Additional failure-first archive mutations reject executable and symlink member flags even when bytes and recomputed archive checksums agree. The official Swift data hostname has a focused allowlist regression that rejects lookalike hosts. Source-decision regressions account for every changed or retired pin while preserving the earlier snapshot and global review date. An owned-history audit binds all 87 entrypoint hashes and verifies unchanged procedural bodies at the four disputed relabel transitions. These checks do not establish independent originality or client behavior.

## Continued source and provenance review, October 20

Failure-first regressions reject missing or altered owned-origin evidence, mismatched pins, unsafe paths, unavailable revisions, and inappropriate classifications. A retained nonancestor commit is also rejected. Four current skills now declare owned adaptation with verified public Git and MIT license hashes. The preserved historical audit remains bound to its original revision.

A separate regression accounts for every new source decision against a frozen baseline, and the exact ASVS document authority exception rejects URL variants. These checks support classification accuracy and deterministic consistency. They do not close the broader originality or installed-client behavior gates.

The continued online source checkpoint matches all 62 active authorities. Eight content bindings use substantive first-party JSON, Markdown, or versioned documentation sources, and three reviewed sources retain their marker kinds. All failed intermediate observations remain linked from the ledger. The primary-authority exceptions are three exact document URLs; raw repository links otherwise retain the owned-source boundary. These checks do not establish independent originality or client parity.

## Retained authoring label corrections, October 20

The [40-skill review](audits/clean-room-declaration-review-2026-10-20.md) binds six owned creation batches and private retained-write identities. New regressions check complete scope against the reviewed baseline, creation and focused-file hashes, metadata-only canonical changes, preserved authority fields, exposure chronology, and explicitly unaccepted qualification. The earlier four-adaptation audit remains a frozen checkpoint. Current declarations are 83 original and four adapted; those counts do not establish independent expression, licensing clearance, or release acceptance.

## Scoped expression review and notice retention, October 20

The [decision packet](audits/scoped-expression-disposition-2026-10-20.md) binds fourteen skills and forty canonical files at its reviewed source. A regression checks the inventory hash, exact Git bytes, the 73 excluded skills, and pending acceptance. Failure-first notice checks demonstrated omission in generated packs and independent exports, and coordinated notice loss in generated Claude source plus a rehashed ZIP. Generators and package validation now preserve the root LICENSE across distributions, exports, and project projections. Offline evaluation receipts include the committed notice, with no client execution. These checks establish notice retention, not universal originality or legally sufficient human contribution.

## Full canonical expression follow-up, October 20

The [full packet](audits/catalog-expression-disposition-2026-10-20.md) adds the remaining 73 skills and revalidates the earlier fourteen unchanged. Three regressions bind complete input/output inventories, owned creation/license objects, exact provenance corrections, historical receipts, and pending acceptance. The forty-label regression is bound to its historical correction commit; current expression changes are checked by the new delta inventory instead of being mistaken for changes to that old audit. The initial full run exposed that stale historical comparison and the suite-count receipt, as well as expected pre-manifest drift. Final passing results must be read with the submitted source and manifest revision.

Both official format validators accepted all 87 canonical skills. Eleven Claude packs passed strict native validation. Two generations produced identical archive checksums; all 87 ZIPs were compared with the prior checkpoint, and the six changed archives modified only their corresponding entrypoint. Notices and all other members were preserved. Public-boundary and repository-independence scans passed; their results are hygiene checks, not acceptance of the proposed originality disposition or installed-client behavior. No model evaluation ran.

## Noncanonical assets and proposed approval, October 20

The [approval packet](audits/originality-approval-2026-10-20.md) binds the complete input inventory and corrected payload while preserving earlier canonical and historical packets. New regressions account for the full scope, dependency/artwork receipts, and explicitly pending policy acceptance. Failure-first tests reproduced missing notices in the Antigravity preview and copyable overlay example; the repaired preview and example projections now carry the exact root LICENSE. No private overlay is assigned the public license by the synchronizer. The attribution-pattern checker now names its limited result explicitly.

Source SVG bytes match a retained completed literal write and all eleven generated copies. The SVG was inspected and rendered locally without installing tools; it uses paths, circles, text metadata, and one rectangle, with no external asset or font. Registry metadata matched all eight exact CI wheel hashes; license declarations and pinned action-license receipts are distinct from redistribution clearance. These tools are not bundled in client distributions. Final validation and source/manifest identities must accompany the submitted proposal; no approval, independent human review, model execution, or release is recorded here.
