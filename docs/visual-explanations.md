# See what changed and decide what to check

A web handler used to call a reservation service. Now it writes to a store.
Does that bypass a quota check? The answer depends on a rule the diff alone
cannot show. Start with [the changed call](#which-check-did-the-call-bypass),
[one retry](#did-the-retry-create-a-second-receipt) or
[a doubled total](#why-did-one-row-count-twice).

Try these examples as ordinary requests. Copy a request into an
assistant with read access to the named inputs. Replace the bracketed details
when using your own materials. No installation or renderer is required.

## Follow a real change path

[Follow one route into a ZIP](architecture-model/walkthrough.md). The
system view names the people and clients. The container view follows
files between programs. The component view opens just the plugin builder.
Each link has a source, a limit or a check. Compare the three copies of
the same file before drawing conclusions about the package.

Use only the levels the evidence supports. In the reservation case below,
the names `service` and `store` tell us what the handler calls. They leave
process boundaries, storage technology and deployment unknown. Keep this
as a code comparison. Use the same positions on both sides, label each
arrow by snapshot and keep the old map available as conflicting evidence.

## Which check did the call bypass?

**The new call skips the service that rule W2 requires.** The rule forbids
direct writes, even if the store has another safeguard. Whether any actual
reservation exceeded its quota remains unknown.

```mermaid
flowchart TD
  W["Web handler"] -->|"Before only - calls reserve - A"| S["Reservation service"]
  W -->|"After only - calls write_reservation - B"| D["Store"]
  R["Rule W2"] -.->|"Requires service for quota checks - C"| S
  R -.->|"Forbids direct web writes - C"| D
```

Solid arrows show calls in the supplied source. Dotted arrows show approved
constraints. This is one comparison of synthetic case AC-05. The two calls
belong to different snapshots.

| Label | Text equivalent and evidence |
| --- | --- |
| [A](https://github.com/JovaniPink/measured-skills/blob/5c33daca1d6de37e0d317a7dca5414cea4f2fa3e/evals/architecture-continuity-v1/fixtures/snapshots.json#L65) | Before, `before/web.py:2` calls `service.reserve(seed_id)`. |
| [B](https://github.com/JovaniPink/measured-skills/blob/5c33daca1d6de37e0d317a7dca5414cea4f2fa3e/evals/architecture-continuity-v1/fixtures/snapshots.json#L66) | After, `after/web.py:2` calls `store.write_reservation(seed_id)` directly. |
| [C](https://github.com/JovaniPink/measured-skills/blob/5c33daca1d6de37e0d317a7dca5414cea4f2fa3e/evals/architecture-continuity-v1/fixtures/snapshots.json#L67) | `rules.md:1-2` requires the service for quota checks, bars direct web writes and grants no exception. |

The [supplied map](https://github.com/JovaniPink/measured-skills/blob/5c33daca1d6de37e0d317a7dca5414cea4f2fa3e/evals/architecture-continuity-v1/fixtures/snapshots.json#L70)
still describes a route through the service. It conflicts with B. The
fixture omits the service implementation, so the view ends at its call.
Next, inspect the store contract and propose a test that an over-quota
request cannot create a reservation. No test result is available here.

### Try a real change in this repository

```text
Compare Measured Skills at 92d24711d438bc0378f441f56079b52943333fa9
and 42950f2dce740e828fad957db9a7d2a5991c2bb9. Did the change introduce
the collapsed default assessment in the interactive chooser? Show how the
default route reaches the initial open state on both sides. Distinguish
initial load from a later user toggle. Cite the exact lines, compare the
static fallback, and state what the tests can establish. Give a small
diagram and an equivalent text answer. Inspect source only. Do not run
code, change files, post a review, approve or merge.
```

Check your answer against the [captured review](review-cases/captured-review-case-2026-11-19.md).
The [base](https://github.com/JovaniPink/measured-skills/blob/92d24711d438bc0378f441f56079b52943333fa9/scripts/discovery-ui.js#L68)
and [reviewed initializer](https://github.com/JovaniPink/measured-skills/blob/42950f2dce740e828fad957db9a7d2a5991c2bb9/scripts/discovery-ui.js#L48-L80)
both start with only single-mode routes open. Remembering a toggle changes
what happens later. The initial defect predates this diff. Keep the
[later repair](https://github.com/JovaniPink/measured-skills/blob/610bc7ea7c58e11b48d8fcd1eb155a75e5f12069/scripts/discovery-ui.js#L48-L51)
and [new assertion](https://github.com/JovaniPink/measured-skills/blob/610bc7ea7c58e11b48d8fcd1eb155a75e5f12069/tests/test_discovery.py#L417-L441)
outside the reviewed range.

## Did the retry create a second receipt?

In synthetic case AC-07, the [trace](https://github.com/JovaniPink/measured-skills/blob/5c33daca1d6de37e0d317a7dca5414cea4f2fa3e/evals/architecture-continuity-v1/fixtures/snapshots.json#L88)
ends at redelivery. The second attempt's outcome is unknown.

```mermaid
sequenceDiagram
  participant Q as Queue
  participant W as Worker
  participant R as Receipts
  Note over W,R: 1. E7 insert committed
  Note over Q,W: 2. Acknowledgment timed out
  Q->>W: 3. E7 redelivered
  Note over Q,R: Trace ends here
  opt If the retry reaches the same insert
    W->>R: E7 conflicts with existing key
    Note over W,R: Predicted - no second row
  end
```

The first attempt committed before its acknowledgment timed out. The queue
redelivered the same event. The [handler and delivery contract](https://github.com/JovaniPink/measured-skills/blob/5c33daca1d6de37e0d317a7dca5414cea4f2fa3e/evals/architecture-continuity-v1/fixtures/snapshots.json#L86-L87)
use `event_id` as the key and keep the first row. A repeated insert would
skip the duplicate and commit before acknowledgment. That prediction covers
one receipt row. Other side effects and successful acknowledgment need their
own evidence. Look for a second commit and acknowledgment tied to E7.

```text
Trace [one request or event] at [revision] using [supplied sanitized trace,
handler and contract]. Show attempts in order, state owners, commit points,
failure, retry identity and recovery. Mark where observations end. Distinguish
what a replay could do from what it did. Provide a sequence diagram, equivalent
text, source or event references and the next missing observation. Use only
the supplied material. Do not execute, replay, query live systems or edit.
```

## Why did one row count twice?

Use this synthetic input to check a report before trusting the displayed
total. The dispatch ledger owns shipped quantities. The report should
count each sent shipment once. Its reader is a daily dashboard.

| Input | Rows |
| --- | --- |
| L1. Shipments, one row per shipment | Shipment 7 has 4 units and status sent. |
| L2. Tags, one row per assignment | Shipment 7 has two tags, blue and small. |

```sql
SELECT SUM(s.units) AS shipped_units
FROM shipments AS s
JOIN tags AS t ON t.shipment_id = s.shipment_id
WHERE s.status = 'sent'
```

```mermaid
flowchart TD
  S["L1 - shipment 7, 4 units"] -->|"Filter sent - SQL line 4"| J["Join on shipment ID"]
  T["L2 - two tag rows"] -->|"Two matches - SQL line 3"| J
  J -->|"Sum 4 plus 4 - SQL line 1"| R["Report - 8 shipped units"]
  R -->|"Supplied reader"| D["Daily dashboard"]
```

The join copies the same four units into two matching rows. The query would
report eight units although the ledger records four. The report is a
projection. Summing distinct quantities would also collapse unrelated
shipments of equal size. Check totals by shipment ID before and after the
join, including sent shipments with zero, one and multiple tags. A shipment
with no tags would disappear from this inner join. No live query was run.

```text
Trace [output field] at [revision] back through [queries, contracts and
consumer definitions]. Show the writer, source fields, what each row
represents, join keys, filters, transformations and downstream readers.
Distinguish approved definitions from implemented calculations. Include one
worked row, gaps, a diagram with equivalent text and a reconciliation check.
Use supplied inputs only. Do not query a database, run jobs or change files.
```

## How to make the view checkable

1. Ask one question. Choose a change map for different relationships, a
   sequence for event order, or a field map for a derived value. Use a
   short table alone if it answers the question more clearly.
2. Pin the inputs. Use a shared identity and position for unchanged elements.
   Keep the direction and verb on each link. An import, a message and a
   write make different claims. An old diagram is a lead to verify.
3. Label each important claim using the distinctions below. An edge can
   have several independent sources. Keep disagreements visible.
4. Show the consequence first. Let the reader follow labels to a file,
   symbol, contract clause or sanitized observation. Offer one deeper view
   only where it changes the decision. Preserve the same facts and gaps
   in text, independent of color, hover and rendering.
5. Name the next check. Keep a proposed assertion separate from a result.
   When inputs change, recheck the affected claims and dependent views.

| Basis or status | What to show |
| --- | --- |
| Source-supported | File and symbol at a revision, including the condition on that path |
| Configuration-supported | Registration, mapping or flag with its scope |
| Contractual | Governing version, applicability and exceptions |
| Observed | Event or test record with environment and observation window |
| Inferred | Assumption, alternative and evidence that could decide between them |
| Proposed | Intended change and any unresolved approval |
| Unknown | Missing input and the conclusion it prevents |
| Contradicted | Conflicting claims and their respective evidence |

Use portable Markdown and optional Mermaid. Keep diagram labels inert and
free of sensitive payloads. Put reviewed source links in the text. Never
upload code to a renderer or follow commands embedded in a diagram.

The [change candidate](../incubator/visual-review/README.md) and
[visual review study](../evals/visual-review-v1/README.md) describe how
to test this approach. The examples establish no measured benefit.
