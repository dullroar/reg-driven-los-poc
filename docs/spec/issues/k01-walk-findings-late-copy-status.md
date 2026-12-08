---
id: k01-walk-findings-late-copy-status
spec_ids: [DL-14]
kind: unclear
status: applied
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

## Resolution

Owner decision of 2026-12-08, applied to the specification (revision 3). It is marked **[P: owner decision 2026-12-08; counsel to confirm]** in the specification. Option (b) chosen: "promptly" for the valuation copy (DL-14) is a parameter of the institution, `valuation_copy_prompt_days`, with default 0, set after a check of the official comments to § 1002.14(a)(1). A delivery after the completion date plus that number of days is `missed`. Applied in section 1.2 (new parameter) and section 7.2 ("Promptly, for the copy of a valuation"). Code follow-up: `s01-spec-revision-3-code-followups`, item 14 (the code gives `met` to a late delivery now).
