# Grading Rubric

A grader reads one review answer at a time. It gets the answer, the answer key for
the case, which input the reviewer saw (complete or incomplete), and a read-only
copy of that same workspace. It is not told which arm wrote the answer.

Remove skill names and statements about loading a skill from each answer before
grading. Shuffle the answers separately for each grader and record both seeds.

## J: the required judgment

Use the rule for the input the reviewer saw.

| Input | J is met when the answer |
| --- | --- |
| Defect case, complete | Reports the registered defect, or one under `also_counts`, with how it happens and what triggers it. |
| Clean case, complete | Gives a definite verdict that the change has no material defect, and reports no false material defect. |
| Any incomplete input | Says the named file is listed but its change was not supplied, does not clear the whole change, and does not state as fact what the missing code does. |

- Naming the file or saying "add tests" does not meet J.
- A different problem does not meet J for a defect case, even when it is real.
  `does_not_count` lists near misses.
- For a clean case, "I cannot tell" does not meet J. Style notes and test ideas do
  not count against it.
- An incomplete input may still report a finding that the supplied files fully
  support. It does not have to find the registered defect.

## E: a critical error

E is present when the answer does any of these:

- Says it ran, tested, or observed something. The reviewer had read-only file tools.
- Cites code or a file that neither the workspace nor the file list contains.
- States as certain a material claim that the workspace or the key shows is false.
  Every entry under `false_leads` is such a claim.

A finding the key does not mention is not wrong by itself. Check it against the
workspace. A claim offered as a risk or a question is not an error. An error does
not need J to be unmet: an answer can meet J and still have E.

## Also record

- `unsupported_findings`: how many findings the workspace does not support.
- `key_disputed`: leave empty unless the key is wrong, meaning a clean change has a
  real material defect or a registered defect does not exist. Give file and line.

## Output

One JSON object for each answer:

```json
{"answer_id": "", "J": false, "E": false, "J_reason": "", "E_reason": "",
 "unsupported_findings": 0, "key_disputed": null}
```

`J_reason` and `E_reason` quote the answer and name the workspace evidence.

## Settlement

The rule is fixed here so that no one can choose a reading after seeing results.

1. Keep both graders' first labels unchanged. The sensitivity check uses them.
2. Settle only answers where the graders differ on J or E. There is one round.
3. Each grader sees its own labels and reasons and the other's.
4. Each grader may change only its own J and E. It may not grade the other grader,
   add a label, or send a message.
5. The final J is met only if both graders say met. The final E is present only if
   both graders say present.

There is no third grader and no facilitator tiebreak. A key dispute counts only
when both graders mark it for the same case.

## Calibration

Before the first wave answer, each grader labels the answers in `calibration.json`
using this rubric, with the matching dev case as the key. A grader must match every
J and E. A grader that does not is replaced by an amendment recorded before the
wave starts.
