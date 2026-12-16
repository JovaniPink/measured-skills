# Find your next workflow

Start with [the offline chooser](../dist/discovery/index.html) or its
[plain-text guide](../dist/discovery/guide.md). Download the HTML file and open it
locally; GitHub shows its source. It needs no server, login, network or installation.
The Studio's `/skills` page pins its own export, which can be older. Compare the source revision shown there.

## Start with your part of a code review

Choose **Prepare a change for review** when you need to explain your change to a
reviewer. Choose **Review a change** to find defects in a specific diff. Choose
**Address review feedback** to decide which comments apply to the current code.
These requests inspect and prepare a result without editing or sending it.

The [review lifecycle guide](code-review-workflow.md) has a ready-to-copy request
for each role, a 5-dimension coverage table, and a synthetic retry example. For
changes where a small diagram and equivalent text table make relationships or
event order clearer, use [the shared visual guide (0.20 docs milestone)](visual-explanations.md)
and [the C4 route-to-ZIP walkthrough](architecture-model/walkthrough.md). For a
real revision-bound review from this repository, read the
[captured review case](review-cases/captured-review-case-2026-11-19.md) and the
[review casebook](review-cases/README.md). Use only the guidance the task needs;
completing a review does not require a chain of skills. For a repair you are ready
to make, use **Finish existing work** below and select the scope you intend.

If the problem is a growing review queue or lost system context, start with
[review as part of the delivery system](review-systems-thinking.md). For a prompt,
judge, tool, or retry change, use [the feedback-loop audit](prompt-feedback-loops.md).
It separates recovery within one task from learning across versions.

## Check which source you opened

An old checkout can show old names and omit routes that are already merged.
Before comparing the catalog or copying commands, run these in the repository:

```sh
git status --short
git branch --show-current
git log -1 --oneline
```

Compare that revision and the chooser's displayed source with the version you
intend to use. A clean checkout can still be old. An empty branch name means a
detached historical snapshot; keep it labeled as such. Do not overwrite dirty
work or upgrade an installed client to make a documentation example match.

For an authorized update, fetch the intended remote and inspect the difference.
A clean default-branch checkout that is only behind can advance with a fast-forward.
Feature branches and divergent history need the project's integration rules;
do not reset, rebase or force-push this catalog. Read the guide from the reviewed
checkout. On a Mac, `open dist/discovery/index.html` opens its local chooser.
The chooser's source, release manifest source, Git head and installed skills can
have different identities; each must match the claim being checked.

## Start with the unfinished task

Choose **Finish existing work**. If you need to know where things stand, use
**Find out what remains - no edits**, which is already expanded in the chooser.
You only need the repository and the task or PR. You do not need to know the
branch, comparison revision, skill name, or plan filename: the assistant discovers
those from the project and asks if it cannot identify the target safely.

For example, a fictional half-finished PR might produce: "The API repair is
present; the browser recovery path is unverified. Next, inspect that path before
choosing a repair." That is an assessment, not a claim that the feature works.

Choose another finish line only when you want it:

| Choice | What you receive | What it permits |
| --- | --- | --- |
| Find out what remains - no edits | Done, unfinished, uncertain and blocked work, with evidence and one next step | Inspection of existing evidence; no edits or test runs |
| Finish a local repair - no push | A scoped repair, relevant check results and remaining gaps | Local edits and checks; no commits or external writes |
| Update this draft PR - no merge | Scoped commits, draft updates and an exact-revision handoff | Ordinary pushes and technical replies to existing findings on the named PR, within three review rounds and 30 minutes of cumulative waiting |

Select your client and leave **Ordinary request** selected unless you have verified
the installed skill entry. Copy the request, replace its placeholders, and send it
to your assistant. The chooser does not run anything. The request's scope takes
effect when you send it; preserve any narrower constraints you already set.

You can stop after the assessment. If you choose repair, use its identified next
step as context; do not restart a planning exercise for an already clear change.
Local repair uses local checks. Provider-backed checks, production access and
additional model calls need separate authorization for the task. If those checks
are unavailable, keep the gap visible and continue the authorized local work.
A familiar response does not prove that a skill loaded or that work is complete.

## Explain a PR before judging its scope

Choose **Review a change**, then **Explain this PR and check its scope**.
Supply the PR, working-tree comparison, or pasted diff, along with the
approved outcome and constraints. Expect an inventory of what changed,
then a review of what each addition contributes to the approved work.
Missing rationale is a question, not proof that deletion is safe. This action
does not edit, run tests, launch reviewers or publish.

The following example is synthetic, not an observed client result. Imagine a
PR whose ticket asks to show the last sync time in settings and retain the
existing sync schedule. The diff displays the saved timestamp and adds a
one-minute polling loop.

| Part of the report | Synthetic example |
| --- | --- |
| What changed | The settings view renders the saved timestamp. A new timer requests sync status once a minute while the view is open. |
| What fits the request | Displaying the timestamp meets the ticket. The polling loop changes how often the view requests status. |
| Next decision | Check whether the approved work requires live updates. The existing timestamp can serve the display requirement on its own. |
| Evidence and stopping point | Findings come from the supplied diff and ticket. Return the report and stop after the read-only review. |

Use [the scope review reference](../skills/review-code-change/references/explain-and-check-scope.md)
for the report format. Choose **Review without editing** when the task is a
defect review.

Try the pinned chooser with the [five-minute participant sheet](acceptance-0.19-participant.md).
Keep the copied requests as exercise responses.

## Use the guide with the skills you actually have

The chooser describes catalog 0.19.0. Check which version your client has installed. If your
client still has `v0.16.0` or 0.18, a 0.19 command can be missing even though its older
capability exists. Check the [name and pack migration](migration-0.19.md); do not combine an
old pack name with a new skill name or install an alias to make a prompt work.

Before sending a Codex or Claude Code prompt, select the exact installed entry.
The interactive chooser defaults to **Ordinary request**, which works without
selecting a skill. Choose **Verified installed skill** only after checking its
source; the resulting prompt includes the native command. The text-only guide
also gives ordinary requests and identifies the optional native entry. Neither
request style proves that a skill loaded.

If you use another example whose entry is missing or ambiguous, remove its leading
`$pack:skill` or `/pack:skill` token before sending the ordinary request. Say that
skill loading is unverified. The fallback sentence inside a prompt cannot make a
client accept an unknown native command. Preserve the same scope and finish line.

The core profile supplies assessment, diagnosis, review, and verification. It
does not include `execute-plan` or `publish-change`. The action card identifies
those additional entries. Antigravity prompts request authorized work in ordinary
language without invoking its excluded explicit-only workflows. None of these
steps requires changing your installation to read or use a request.

Replace placeholders and carry forward your actual constraints. For example,
if checks must not be rerun, replace a copied instruction to run checks with
"Inspect existing check evidence and source only; do not rerun tests. Report the
untested scope." A generic repair prompt must not override that constraint.

Catalog **0.19.0** has 91 skills in four distribution packs. Start with the
nine-skill `finish-work-core` profile, adding a stack only when needed. Do not
activate all packs merely to find one task. The preserved 0.18 candidate has its
own acceptance and release work; 0.19 inherits none of those observations as a pass.

Use [the migration guide](migration-0.19.md) before any later installation change.
For deeper help, see [finish existing work](finish-existing-work.md),
[code review](code-review-workflow.md), [feature development](feature-development-workflow.md), and
[the complete catalog](skill-catalog-reader-guide.md). The chooser is the single
beginner entry point; these documents explain a selected route in more depth.

[Acceptance exercises](acceptance-0.19.md) are prepared, not completed.
[Merged status and remaining gates](release-status.md) separate source delivery
from installation, release, and website publication.
[Source and research decisions](audits/discovery-0.19.md) distinguish facts from proposals.

For upgrades, refactoring, queries, replay and Swift diagnosis, search the chooser.
[Workflow depth and evidence limits](workflow-depth-0.19.md) explains these routes.

For a **flaky test** or **intermittent failure**, choose **Diagnose an intermittent
failure**. It allows bounded safe local investigation, without edits or retries
until green. For **reviewers disagree**, choose **Resolve conflicting review
findings**. It compares evidence and options without running checks or treating
reviewer consensus as approval. See [operational workflows](operational-workflows.md)
for examples and the difference between diagnosis, decisions and execution.

For questions about model usage, background work or delegated permissions, read
[client usage and permissions](client-usage-and-permissions.md). Session counts,
token estimates and account billing prove different things; a reviewer role does
not create its own permission boundary.
