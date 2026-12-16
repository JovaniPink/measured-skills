# Prompting updates and multi-loop guardrails

December 16, 2026. This note follows up on [Which prompting skills does the catalog need?](prompting-2026-11-24.md)
after rechecking official vendor prompting documentation and reviewing how
Measured Skills guides teams running repeated agent workflows. The catalog
decision is unchanged: keep the existing prompting and evaluation skills
(`draft-prompt`, `review-engineering-prompt`, `design-agent-evaluations`, and
`author-skill`), add no new prompting skill during the current freeze, and fold
the durable guidance into [Write a prompt you can check](../prompting.md),
[Audit prompt feedback loops](../prompt-feedback-loops.md),
[Follow a change through review](../code-review-workflow.md), and
[Code review as part of the delivery system](../review-systems-thinking.md).

This is a documentation review. It includes no model trials, no changes to `skills/`,
and no changes to generated plugin, ZIP, or discovery files.

## What changed across official vendor pages since November 24

Every official documentation URL below was checked on December 16, 2026.
`Using GPT-6.3` and `Prompting Claude Opus 5.5` were read directly in a rendered
browser; the Claude Code pages, OpenAI model optimization page, and Google Cloud
redirect were fetched directly; client-rendered body text where unavailable in
plain fetch was verified separately against official platform documentation.

| Official source | Observed status on December 16, 2026 | Material shift or reinforcement for Measured Skills |
| --- | --- | --- |
| [OpenAI, Using GPT-6.3](https://developers.openai.com/api/docs/guides/latest-model) | Moving URL now resolves to `Using GPT-6.3` (`gpt-6.3-astra`), updated from GPT-6.2 on November 24. Read directly in browser. | Recommends starting from existing prompts and removing broad formatting, coding-style, and frontend-design instructions one at a time while comparing on the same tasks. Distinguishes standard reasoning effort (`max`) from `Persistent mode` (up to 24h), notes unsupported `mode: "pro"` and `service_tier: "ultrafast"` settings, and highlights independent judgment, clear task-completion checks, update cadence, and omitting internal troubleshooting notes when writing for others. |
| [OpenAI, model optimization](https://developers.openai.com/api/docs/guides/model-optimization) | `HTTP 200`, checked directly. | Confirms that self-serve fine-tuning training-job creation for eligible existing customers ended December 15, 2026, points evaluation workflows to Promptfoo, and recommends starting new API work on `gpt-6.3-astra` before investing in custom optimization. |
| [OpenAI, prompting GPT-6.2 in Codex](https://learn.chatgpt.com/guides/prompting-gpt-6-2-astra) and [ChatGPT prompting](https://learn.chatgpt.com/docs/prompting) | `HTTP 200`, checked directly. | Reinforces colleague-style briefs that state what the reviewer will inspect, revisiting repetitive brevity instructions, matching effort to task depth, and granting explicit permission for parallel subagents where appropriate. |
| [Anthropic, Prompting Claude Opus 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5) | `HTTP 200`, read directly in browser. | Thinking is always on (`thinking: {"type": "disabled"}` returns `400`), with `medium` as default `effort` (`low`, `medium`, `high`, `xhigh`, `max`, plus beta `per-message effort`). Warns to remove legacy instructions asking the model to write out its reasoning (which can trigger `reasoning_extraction` refusals) and system lines telling Claude to think carefully. Recommends randomized-ID `<pasted_content id="...">` wrappers for user-pasted text, re-testing visual scaffolding built for earlier models, and capping automatic continuations at 2 to 3 turns after text-only `end_turn` reports. |
| [Anthropic, Claude Code best practices](https://code.claude.com/docs/en/best-practices) | `HTTP 200`, checked directly. | Separates deterministic enforcement (hooks, permission rules, sandboxes) from non-deterministic guidance (`CLAUDE.md` kept short, path-scoped rules, and on-demand skills for team procedures). Lists outdated prompt habits teams can stop using: emphatic `ALL CAPS` rules, "do not be lazy" loop nudges, static repo layout dumps in `CLAUDE.md`, "think hard" prose, and subagents used merely to improve single-task quality. |
| [Anthropic, Claude Code prompt library](https://code.claude.com/docs/en/prompt-library) | `HTTP 200`, checked directly. | Emphasizes describing the outcome rather than micromanaging file steps, pairing prompts with a check the assistant can run, and explaining why each example works so readers can adapt it. |
| [Anthropic, general Claude prompting](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) | `HTTP 200`, checked directly. | Unchanged core structure: direct instructions, examples, XML tags for complex inputs, long-context layout, and explicit formatting control. |
| [Google Cloud, Gemini platform prompt design](https://docs.cloud.google.com/gemini/platform/models/prompts/prompt-design-strategies) | Earlier `gemini-enterprise-agent-platform` path redirects to `gemini/platform/models/prompts/prompt-design-strategies` (`HTTP 200`). | Covers task, system instructions, few-shot examples, context, and a prompt health checklist. Still presents step-by-step reasoning prompts as an option, which contrasts with Opus 5.5's warning against reasoning-reproduction prompts. Applies to Google Cloud Gemini prompts, not Antigravity app or CLI skill loading. |

## Cross-vendor technical takeaways

1. **Subtraction is a routine prompting step.** Current OpenAI and Anthropic guidance both advise deleting outdated formatting rules, reasoning-extraction prompts, and legacy workarounds after a model upgrade rather than stacking new rules on top of old ones.
2. **Ask for checkable evidence, not hidden chain-of-thought.** Because Google Cloud's Gemini documentation still mentions step-by-step reasoning while Anthropic warns that asking Opus 5.5 to write out its reasoning can trigger `reasoning_extraction` refusals, portable prompts should ask for observable proof (source lines, applied rules, and check results) instead of internal deliberation.
3. **Keep shared skill catalogs lean.** Adding overlapping prompting skills would push `measured-workflows` further past its 6,000-character discovery warning before human chooser testing finishes.

## Multi-loop guardrails for Measured Skills

When a team moves from one assistant task to several recurring agent workflows on
the same repository, single-prompt craft is no longer enough. Five engineering
principles guide our documentation updates:

1. **Put each rule in the lowest layer that holds.** Keep one-time preferences in
   the prompt, recurring team requests in a repository-local playbook, short
   always-on constraints in root project instructions, specialized procedures in
   path-scoped rules or on-demand skills, and non-negotiable invariants in
   deterministic hooks, schemas, or CI checks.
2. **Bound queues with backpressure.** Cap open pull requests per automated
   workflow and pause new generation when unreviewed changes reach that cap, so
   automation cannot bury reviewers in stale diffs and rebase churn.
3. **Prevent overlapping writers.** Assign one writer per generated asset or
   delivery lane, and pause the loop when merge conflicts cross a chosen
   threshold instead of letting two loops revert each other.
4. **Separate work execution from instruction editing.** Keep a worker loop from
   weakening its own instructions, rubrics, or checks, and review instruction
   subtraction in a separate pass tested on held-out tasks.
5. **Protect review independence and team comprehension.** On high-risk changes,
   let an independent reviewer reconstruct behavior from the diff before reading
   the pull request narrative, and require maintaining engineers to understand
   governing contracts and recovery paths rather than relying on fast rollbacks
   to absorb comprehension debt.

These are repository design principles to test against actual team outcomes, not
measured effectiveness claims for this catalog.

## What belongs in Measured Skills docs vs. project repositories

| Pattern | Public Measured Skills doc | Owning project repository |
| --- | --- | --- |
| Five-layer rule placement and model-upgrade subtraction | Short checklists in [prompting.md](../prompting.md) | Actual prompt, hook, and skill pruning tied to repository evaluations |
| Team prompt playbooks and ask-to-mode lookup tables | Generic structure and CLI-default examples in [prompting.md](../prompting.md) | Domain-specific modes, private operational rules, and local command names |
| Dated-scope headers for campaign or incident prompts | Boundary rule in [prompting.md](../prompting.md) so saved prompts do not override `AGENTS.md` | Dated folders, active sprint scopes, and team policies |
| Queue backpressure, single-writer ownership, and instruction isolation | System controls in [prompt-feedback-loops.md](../prompt-feedback-loops.md) | Actual pull-request caps, merge-conflict thresholds, and CI runner wiring |
| Diff-first cold reads and comprehension debt | Review guidance in [code-review-workflow.md](../code-review-workflow.md) and [review-systems-thinking.md](../review-systems-thinking.md) | Team review policies, ownership maps, and post-release checks |
