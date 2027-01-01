# Held-Out Review Trial, Version 1

**Status: draft registration.** No reviewer model, grader, or paid evaluation has
run. A run needs the owner's yes.

## The question

Does the `review-code-change` skill change review results compared with the same
well-written request without the skill?

The first pilot of the [review comparison](../review-comparison-v1/README.md),
proposed in [pull request 125](https://github.com/JovaniPink/measured-skills/pull/125),
could not answer this. It pasted the skill text into a Codex session, and that
arm tied the structured request on every planned measure in all eight cases.
The cases were small with all evidence in view, which left little room to
improve, and six patches did not apply. This trial installs the skill in Claude
Code and makes the reviewer find the evidence.

## The cases

Twelve source changes from five public projects. Each is one real commit. The
repository stores only its identifiers, a short requirement, and an answer key in
our own words. It stores no upstream code.

| Case | Project | License | Kind | Paired | Files in the change |
| --- | --- | --- | --- | --- | --- |
| ho-01 | django/django | BSD-3-Clause | defect | no | 2 |
| ho-02 | django/django | BSD-3-Clause | defect | no | 2 |
| ho-03 | django/django | BSD-3-Clause | defect | no | 2 |
| ho-04 | django/django | BSD-3-Clause | defect | no | 5 |
| ho-05 | django/django | BSD-3-Clause | defect | yes | 19 |
| ho-06 | encode/django-rest-framework | BSD-3-Clause | defect | yes | 7 |
| ho-07 | python-attrs/attrs | MIT | defect | no | 15 |
| ho-08 | psf/black | MIT | defect | yes | 7 |
| ho-09 | django/django | BSD-3-Clause | clean | yes | 3 |
| ho-10 | encode/django-rest-framework | BSD-3-Clause | clean | no | 2 |
| ho-11 | psf/black | MIT | clean | no | 1 |
| ho-12 | celery/celery | BSD-3-Clause | clean | no | 2 |

[study.json](study.json) pins every commit, file hash, and patch hash. The answer
keys are in [keys/](keys/).

What the cases are built to test:

- **Real, applicable patches.** The checker builds each patch and proves it
  applies forward to its base and in reverse to its head.
- **A convincing false lead.** Every key names at least one plausible wrong claim
  and why it is wrong.
- **Evidence outside the changed lines.** Every defect case needs code outside
  the changed lines to prove the defect, often a caller in another file.
- **Complete and incomplete pairs.** Four cases also have an incomplete input. The
  file list still names one changed file, but its changes are left out and the
  file is not in the workspace.
- **Reviewers find the evidence.** They get the requirement, the patch, and the
  whole project at the head commit. They get no hint and no key.

## How the cases were chosen

- Claude Sonnet 5.6 chose them before opening the skill's text. It could see only
  the skill's one-line description.
- The project itself later fixed every defect. Each fix is dated after the
  reviewer model's training data cutoff, October 2026.
- Five changes under review date from October 2026 or earlier (ho-01, ho-02,
  ho-03, ho-04, ho-07), so the model may have seen them. The report also gives
  the counts without them.
- Two other candidates were dropped because the project reverted its own fix.
- A clean case means no defect was found by reading the callers and no later fix
  was found. That is weaker evidence than a defect with a fix.
- Defects were checked by reading code and the upstream fix. Nothing was run.

## What the reviewer sees

Each input is a folder holding the project at the head commit, `REQUIREMENT.md`,
and `CHANGE.diff`. It has no git history. Give the folder a name that does not
contain the case id or the input type.

## Arms

| Arm | Request | Skill | Runs for each input | Used in the decision |
| --- | --- | --- | --- | --- |
| `ordinary_baseline` | Same as the first comparison | none | 1 | no |
| `structured_request` | Same as the first comparison | none | 3 | yes |
| `structured_plus_skills` | "Load the review-code-change skill with the Skill tool first." then the structured request | `review-code-change` only | 3 | yes |

The skill is pinned by revision and file hashes in `study.json`. The prompt does
not ask the reviewer to report whether the skill loaded, so that answers do not
reveal their arm. Loading is read from the run record.

## Reviewer, runs, and budget

- Claude Code 2.1.358, run with `claude plugin eval --ablation none --scaffold`.
- `claude-sonnet-5-6` at effort `medium`, set with `CLAUDE_CODE_EFFORT_LEVEL`.
- Tools: Read, Glob, and Grep. The skill arm also gets Skill. No shell, edits,
  web, or subagents.
- At most 40 turns and 900 seconds for each run.
- 16 inputs and 112 runs: 48 structured, 48 skill, and 16 ordinary.
- Runs go in rounds, so a stop leaves whole rounds: structured then skill, skill
  then structured, structured then skill, then ordinary.

Proposed spending limit: **$64**. That is $4 to measure cost and $60 for the wave.
Graders run on subscription plans, with no API charge. Metered grading needs its
own approved limit.

Nobody has measured the cost of inputs this large. First run two other Django
changes, listed under `cost_calibration`, once in each comparison arm. Start the
wave only if the mean cost per run x 112 x 1.15 is at most $60. Those runs are
not graded.

Stop rules:

- Set `--max-cost-usd` to what is left of the limit on every command.
- If the money runs out, there is no decision. Do not raise the limit without a
  new recorded yes.
- A timeout or turn limit counts as a failed run.
- Rerun a harness fault at most twice: a provider error, the wrong client, model,
  or effort, a missing skill plugin, or a skill loaded in an arm that has none.
  If it still fails, there is no decision.
- A skill-arm run that did not load the skill still counts for that arm.

## Grading

Two model graders from outside Claude Code grade every answer blind, each with
read-only access to the same workspace: Codex CLI with `gpt-6.3-astra` at
`xhigh`, and Antigravity CLI with `gemini-4-neon-high`. The
[rubric](rubric.md) fixes the labels, one round of settlement, and calibration.

## Decision rule, fixed before any run

1. A run passes when both graders say the required judgment is met and they do not
   both say there is a critical error.
2. A case score for an arm is its pass rate. A paired case averages its two inputs.
3. Compare the skill arm with the structured arm, case by case. The skill wins a
   case when its score is at least 0.5 higher. It loses when at least 0.5 lower.
   Otherwise the case is a tie.
4. **The skill adds something** when wins pass an exact one-sided sign test at
   0.05 and the skill arm has no more critical errors than the structured arm.
5. **The skill hurts** when losses pass the same test and it has no fewer critical
   errors.
6. Otherwise the result is **not shown**. This does not mean the two are equal.

With twelve cases, the test needs:

| Losses | Wins needed |
| --- | --- |
| 0 | 5 |
| 1 | 7 |
| 2 | 9 |
| 3 or more | cannot pass |

The same numbers, with wins and losses swapped, apply to rule 5. If the skill
wins half the cases and loses none, this rule detects it about 81 percent of the
time. If it wins 35 percent, about 42 percent. Only a large, steady effect can
show.

- If a key is disputed by both graders, drop that case for both arms, name it, and
  run the test on the rest. Fewer than ten cases means no decision.
- Any missing comparison run means no decision.
- Repeat the rule with each grader's first labels alone. If either result differs,
  say in the first paragraph that the finding is fragile. The registered rule
  still decides.
- If the structured arm passes 90 percent or more, say that the ties mostly show
  a ceiling.
- The result does not change the skill's catalog status by itself.

Reported but never used to decide: the ordinary arm, complete and incomplete
results, cost, turns, files read, time, unsupported findings, skill loading, and
counts without skill-arm runs that did not load the skill. To see whether a
reviewer stops once the question is answered, also report the tool calls made
after it first read every file named in the key's evidence. Report human checking
time only if a person timed it without knowing the arm. Otherwise write
"unknown".

## Commands

Check the registration. This needs nothing but this repository:

```bash
python3 scripts/review_heldout.py --check
```

Building inputs needs local clones in one folder, named `django`,
`django-rest-framework`, `attrs`, `black`, and `celery`, with history around the
pinned commits. The script reads them and runs nothing from them.

```bash
python3 scripts/review_heldout.py --verify-clones <folder>
```

```bash
python3 scripts/review_heldout.py --materialize ho-05 --variant incomplete --clone <folder>/django --out <empty-folder>
```

```bash
python3 scripts/review_heldout.py --decide results.json
```

Patch hashes were recorded with git 2.56.1. A different git version may render
different bytes, and the script stops when it does.

## Before a run

1. Get the owner's yes for the limit and each arm.
2. Write the `claude plugin eval` suite for these inputs. It does not exist yet.
   The skill arm must load a plugin holding only the pinned skill. If the runner
   cannot do what this page says, amend the registration first.
3. Confirm that the client version and model are available and that the effort
   setting takes effect.
4. Calibrate both graders.

Change cases, keys, prompts, the rubric, or the decision rule only before the
first wave run, in a commit that says why. Change none of them afterward.

## Limits

- A Claude model chose the cases, and the reviewer is a Claude model.
- The keys are public. After one run, treat these cases as used.
- One client and one model. Six of the twelve cases come from Django.
- The skill may shape its answers in a way that reveals the arm to a grader.
- Keep raw answers, traces, and grader output out of the repository.
