---
id: a01-catalog-loan-requirements
spec_ids: ["3.13", "183", "184", "186", "189", "191", "192", "193", "194", "198", "201", "202", "206", "209", "211", "212", "213", "214", "215", "216", "218", "221", "223", "224", "225"]
kind: gap
status: applied
---
## What the specification says

Section 3.13 gives `LOAN` and `DISBURSEMENT` as plain lists of names. It gives no type, no obligation class and no requirement ID. Part I gives the requirements 183 to 225 for CECL, ICFR and FCA reporting.

## The problem

- No attribute carries a class. A name that comes from a plain list has no class in the specification.
- Some requirements of Part I match no name of 3.13: 186 (cash-flow schedule), 189, 191, 192, 193, 194 (expected loss), 209 (borrower stock treatment), 211, 212, 213, 214, 215 (lineage, audit, interface and reconciliation controls), 216, 218, 221, 223, 224 and 225.
- Some names match only in part: `loan_id`, `consummated_at`, `booked_at` and `purpose_allocation_id` have no plain requirement.

## What this step did (the working assumption, the more restrictive reading)

- Every `LOAN` and `DISBURSEMENT` attribute has class `E` (evidence). A later step can change it.
- The step took the requirement ID only where the match is plain (for example `gl_account_map` carries 205, `call_report_category` carries 217). The rows `loan_id`, `consummated_at`, `booked_at` and `purpose_allocation_id` have an empty `spec_id`.
- The types are the step's choice: `Money` for amounts, `Timestamp` for times, `Year` for `origination_vintage`, `Decimal` for `risk_weight`, `Text` for the categories, `Record` for `gl_account_map` and `participation_sold`.
- The requirements with no attribute stay for the steps that build the controls and the reports.

## Proposed change to the specification

Give each name of 3.13 a type, a class and a **Req** cell, in a table like those of 3.1 to 3.12. Add the missing attributes for 186, 189 to 194, 209 and 216 to 225, or say that a report computes them.

## Resolution

Applied. Section 3.13 has a table for `LOAN` and one for `DISBURSEMENT`, with type, class E and requirement. The empty requirement cells of `loan_id`, `consummated_at`, `booked_at` and `purpose_allocation_id` now have 002, 021 and 008. The text lists the requirements that have no attribute (186, 189, 191 to 194, 209, 211 to 216, 218, 221, 223 to 225): a report or a control computes them, or they wait for the data dictionaries of OI-11.
