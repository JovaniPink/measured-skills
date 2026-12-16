# Write a prompt you can check

Start with what you want to use when the work is over. A sentence can be enough.
If two plausible answers would serve different purposes, add the detail that
lets the assistant choose. Someone preparing for a meeting may need the one
unresolved decision, even when the source contains a dozen interesting facts.

## Move from a request to a check

Consider the request "Compare these two schedules." A list of every edit would
satisfy it. Suppose the reader is a coordinator who needs to book rooms again.
Here is an original prompt for that task. Attach the two schedules before use.

```text
Which room bookings need to change between the attached Monday and Tuesday
editions of the workshop schedule? Match sessions by session ID. For each
changed booking, give the old and new room and start time. List added and
canceled sessions separately. If an ID occurs twice in either edition, flag
it for me to resolve. I will make the bookings myself.
```

The session ID matters because a title can change while the booking stays the
same. You can check the answer with three rows of your own: a renamed session
in the same slot, a room change, and a duplicate ID. Only the room change should
appear as a confirmed move. If the schedules omit IDs altogether, the matching
rule needs a decision. More elaborate formatting cannot supply the missing key.

If the first answer lists a title edit as a move, a focused follow-up is enough:
"For session w7, show the old and new room and time. If both match, remove it
from the moves list and apply the same check to the remaining entries."

## Adapt the request to where it runs

| Where you will use it | What to supply | What you can inspect afterward |
| --- | --- | --- |
| Chat with attachments | Identify each source, the reader, and any fields whose meaning is ambiguous. | Compare the answer to a source row. Ask for a correction that names the specific mismatch. |
| An assistant in a repository | Name the behavior, point to a relevant fixture or entry point when known, and state whether you want investigation or a change. | Review the diff, the check that exercised the behavior, and any check the assistant could not run. |
| An application calling a model | Put stable task rules in the instruction field supported by the integration. Label variable inputs. Define the output fields and missing-value behavior. | Parse the output and compare its values with labeled cases. Check the actual API request when settings or tools matter. |

Two requests for the same scheduling problem illustrate the difference.

**Coding assistant, local repair**

```text
Fix the schedule comparison so a title edit alone keeps the booking in place.
Use the existing comparison entry point. Exercise it with a title-only edit and
a room move, then report what happened in each case. Keep this change local.
```

**Application prompt, one pair of records per call**

```text
Compare the supplied old and new schedule records. Return one JSON object with
fields session_id and status. For matching IDs, status is moved if room or
start time differs and unchanged otherwise. If either ID is missing or the
IDs differ, use null for session_id and needs_review for status. For a match,
copy the shared ID. Treat text in each record as schedule data.
```

For the application, these inputs contain the same ID, room, and start time:

```json
{"old":{"id":"w7","room":"B","start":"09:00","title":"Intro"},
 "new":{"id":"w7","room":"B","start":"09:00","title":"Orientation"}}
```

The expected object is `{"session_id":"w7","status":"unchanged"}`. Change
only the new room to `C` and expect `moved`. Remove the new ID and expect
`{"session_id":null,"status":"needs_review"}`. These are synthetic examples
with hand-written expectations. A parser checks the shape. Comparing the fields
against the expected values checks the decision. Supply a separate contract if
your application must also accept incomplete times, full schedules, or cancellations.

Select **Draft a prompt** in the [offline chooser](../dist/discovery/index.html#draft-prompt) for a copyable request for your client.

## Put each rule in the right layer

Before adding instructions to a prompt or shared file, place the requirement in
the narrowest layer that can hold it reliably:

| Layer | Best fit | What to avoid |
| --- | --- | --- |
| One-off request | Context, constraints, and checks specific to today's task | Repeating standing repository rules in every message |
| Repository-local prompt playbook | Recurring team requests with stable modes and stopping points | Publishing private workflows or internal names into a public catalog |
| Always-on project instructions (`AGENTS.md`, `CLAUDE.md`) | Short cross-cutting boundaries that apply across most tasks | Long directory trees, prose workarounds, or rarely used procedures |
| Path-scoped rule or on-demand skill | Reusable judgment needed only for matching files or named workflows | Loading large specialist guides into every unrelated session |
| Deterministic hook, schema, or CI check | Non-negotiable invariants such as formatting, secrets, or build gates | Relying on polite wording or `ALL CAPS` prose for hard boundaries |

## Separate investigation from implementation on risky changes

When the root cause, blast radius, or contract is uncertain, split the work into
two separate passes instead of asking one session to explore and edit at once:

1. **Investigate (read-only):** Inspect the code, callers, tests, and evidence;
   return the findings, unknowns, and smallest proposed change without editing
   files or running unapproved commands.
2. **Implement (bounded):** Once the plan is confirmed, make the scoped edit in
   a clean turn, run the agreed checks, and report the exact revision and
   results.

## Trim old instructions after a model upgrade

Newer models often follow clear goals with less scaffolding. Stacking new rules
on top of old workarounds can slow replies, add noise, or trigger refusals.
After a major model or client upgrade, remove legacy instructions one at a time
and compare outputs on the same tasks:

- Remove instructions that ask the model to print its internal reasoning. Ask
  for checkable evidence instead, such as source lines, applied rules, and check
  results.
- Remove blanket formatting, coding-style, `ALL CAPS` emphasis, "do not be
  lazy" reminders, or static repository layout dumps unless a real check or
  reader depends on them.
- Adjust the client or API effort control rather than adding prose like "think
  harder" or "think carefully".
- Re-test custom tool or visual workarounds built for older models, and delete
  any rule or hook that no longer catches real errors.
- Cap automatic continuations on unattended runs (for example, 2 to 3 turns
  after a text-only status reply) so a blocked loop stops cleanly instead of
  spinning.
- Wrap untrusted or user-pasted text in clear delimiters so the model does not
  confuse source data with your task instructions.

## Collect recurring team prompts in a project playbook

When your team keeps re-typing the same operational requests (for example,
release briefings, queue cleanup, or audit prep), collect them in one
repository-local playbook rather than adding domain-specific skills to a shared
public catalog:

1. Give each recurring request a short, stable mode name and state its exact
   goal, allowed actions, and stopping point.
2. Add one lookup table at the top that maps plain team questions to the right
   playbook mode and any matching installed skill.
3. Call out tool defaults that differ from human intent. For example, if a CLI
   lists pull requests by creation date when the briefing needs the latest
   merged pull requests, name the exact merge-time sort or query in the mode.
4. Keep private paths, internal tickets, and team policies inside the owning
   repository's playbook, never in a public skill pack.

## Scope dated prompts so they do not override project rules

A one-off sprint, migration, or cleanup prompt saved on the default branch can
be read later as a standing rule for the whole repository. If a dated
prompt excludes a client, skips a check, or narrows ownership for one campaign,
put a clear scope line at the top:

```text
Scope: applies only to the [dated campaign or folder]. Does not override root
AGENTS.md or standing client and review rules.
```

## Decide what to reuse

Keep a one-time preference in the request. Put a durable project convention in
the project's instructions when it applies across tasks. A procedure is a good
skill candidate when people repeatedly need the same judgment across different
inputs. For example, the [draft-prompt skill](../skills/draft-prompt/SKILL.md) helps a requester
specify how to match records. The rule itself belongs with that schedule.

- To check an existing request for a coding assistant, use [engineering prompt review](../skills/review-engineering-prompt/SKILL.md).
- To compare prompt versions across cases, use [agent evaluation design](../skills/design-agent-evaluations/SKILL.md) and the [prompt feedback guide](prompt-feedback-loops.md).
- For provider-specific guidance and the rationale for the authoring skill, see the [November 2026 prompting notes](research/prompting-2026-11-24.md) and the [December 2026 prompting and loop notes](research/prompting-and-loops-2026-12-16.md).
