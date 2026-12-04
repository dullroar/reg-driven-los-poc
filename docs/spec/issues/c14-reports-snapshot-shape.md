# Issue: the shape of the origination snapshot and the table that the reports read (requirement 103, IC-4, IC-5)

Step: c14-reports. Specification: requirements 103 and 104, controls IC-4 and IC-5.

## What the specification says

The origination snapshot freezes the classification at booking, and the YBS report reads it (103). The
specification does not give the JSON shape of the snapshot content.

## What the step builds

The step c13-closing owns the table `origination_snapshot` (`loan_id`, `written_at`, `written_by`, `content`).
The step c14-reports may run before c13 is merged. So `49_reports.sql` holds the same `CREATE TABLE IF NOT EXISTS`.
It is a no-op after `48_closing.sql`. If the columns of c13 differ, the later step must make them equal.
The triggers that refuse UPDATE and DELETE belong to c13.

The reports read these keys of the JSON `content` and no others:

- `determinations`: a list of `{"rule_id", "details", "determination_id"}`. The AR-14 entry holds `young`,
  `beginning` and `small` in `details`. `determination_id` is optional; the lineage query uses it when it is
  there, and else takes the AR-14 determination that was newest at `written_at`.
- `term_sets.booked`: `{"amount", "rate"}` as text of a Decimal.

A snapshot with no AR-14 flags or no booked amount is not counted. The YBS report lists its loan ID under
`unflagged`.

## Other readings

- The booking date of a loan is the date part of `written_at`.
- The board report (IC-6) dates an override by its approval. An override that is not approved is dated by its
  determination. The register has no request date for an override.
- `receive_batch` takes the amount field as an optional argument (default `amount`), because the table
  `interface_batch` has no column for it.

## Proposed change

Add the snapshot content shape to section 3.13 of the specification. The operator decides.
