---
id: c14-reports-snapshot-shape
spec_ids: ["103", "104", "IC-4", "IC-5", "3.13"]
kind: gap
status: applied
---
## What the specification says

The origination snapshot freezes the classification at booking, and the YBS report reads it (103). The specification does not give the JSON shape of the snapshot content.

## The problem

Without a shape, the reports and the booking step can disagree.

## What this step did

The step c13-closing owns the table `origination_snapshot` (`loan_id`, `written_at`, `written_by`, `content`). The step c14-reports holds the same `CREATE TABLE IF NOT EXISTS` in `49_reports.sql`; it is a no-op after `48_closing.sql`. The reports read only these keys of `content`:

- `determinations`: a list of `{"rule_id", "details", "determination_id"}`. The AR-14 entry holds `young`, `beginning` and `small` in `details`. `determination_id` is optional.
- `term_sets.booked`: `{"amount", "rate"}` as text of a Decimal.

A snapshot with no AR-14 flags or no booked amount is not counted. The YBS report lists its loan ID under `unflagged`. Other readings: the booking date of a loan is the date part of `written_at`; the board report (IC-6) dates an override by its approval, or by its determination if it is not approved; `receive_batch` takes the amount field as an optional argument (default `amount`).

## Proposed change

Add the snapshot content shape to section 3.13. The operator decides.

## Resolution

Applied. Section 3.13 has the content shape and the rule for the booking date. The other readings stay in the code.
