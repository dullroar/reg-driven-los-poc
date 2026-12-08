---
id: k01-walk-findings-late-copy-status
spec_ids: [DL-14]
kind: unclear
status: open
---
## What the specification says

Section 7.2 gives DL-14 as "promptly on completion, or 3 business days before consummation, whichever is
earlier". The notes of that section say that the copy row is due on the completion date.

## The problem

In the demonstration, a copy that went out two days after the completion date has the status `met`. The page
shows a due date that is before the delivery, and it gives no explanation. The specification does not say how
many days "promptly" permits. It does not say whether a delivery after the date of the row is `met` or `missed`.

## What this step did (the working assumption)

No change. This is not the more restrictive reading. The more restrictive reading is `missed` for each delivery
after the completion date. It changes compliance marks and expected results, so the owner must decide it.

## Proposed change to the specification

Give the number of days that "promptly" permits, as a parameter of the institution. State that a delivery after
that day is `missed`.
