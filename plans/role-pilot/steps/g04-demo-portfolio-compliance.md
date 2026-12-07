---
id: g04-demo-portfolio-compliance
status: pending
depends_on: [g03-demo-portfolio-core]
touches:
  - src/los/demo
  - data/demo
  - tests/demo
  - data/reference/system_tables.d/g04-demo-portfolio-compliance.csv
  - tests/api/operation_roles.d/g04-demo-portfolio-compliance.csv
lane: none
gate: python3 scripts/dev.py test tests/demo && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Add to the demonstration portfolio the applications that show each compliance mark

## Why

The compliance dashboard must show each of the four marks on the first visit: out of compliance, attention, in compliance, does not apply. The portfolio of step `g03-demo-portfolio-core` holds loans that are in order. A compliance specialist and an examiner need loans that are not.

## Read first

- `plans/role-pilot/reference/decisions.md`, D-5.
- The record of step `g03-demo-portfolio-core` (the form of a portfolio file and the runner) and of step `e01-regime-status` (when each mark comes).
- The seed scenarios `s05-lending-limit-group`, `s06-flood-home`, `s10-hpml-purchase` in `data/seed/` and the acceptance tests in `tests/acceptance/` for the facts that give each outcome.

## Change

- Write the tests first: for each new application, the mark of the regime that the table names.
- Add these applications in `data/demo/portfolio/`:

| File | What it shows | Mark |
| --- | --- | --- |
| `11-late-loan-estimate` | A consumer home loan for which the Loan Estimate did not go out in three business days. The demonstration clock is past the deadline. | Truth in Lending and TRID: out of compliance |
| `12-late-action-notice` | A denied application with no notice of action after the legal deadline. | Equal credit opportunity: out of compliance |
| `13-flood-no-insurance` | A home in a special flood hazard area. The notice went out. No insurance policy is on file. The closing gate blocks. | Flood insurance: attention |
| `14-deadline-near` | A consumer home loan with a legal deadline that is due in two days. | Attention in the regime of that deadline |
| `15-missing-fact` | An agricultural loan with a missing fact, so that one rule is `indeterminate`. A task asks for the fact. | Attention in the regime of that rule |
| `16-hpml` | A higher-priced mortgage loan with the added appraisal duties. | Higher-priced mortgage loan: in compliance or attention, as the facts give |
| `17-over-lending-limit` | An agricultural loan of a group of related borrowers that is over the lending limit. The decision gate blocks. | Lending limit: attention |
| `18-override-waits` | A loan with an override of a rule outcome that waits for the second user. | Attention in the regime of that rule |

- Do not write a row into the database to make a mark. Make each state through the operations and the demonstration clock, as it comes about in real work: an act that a user did not do in time.
- If the product refuses to make one of these states through the operations, that can be a correct control. Write the refused call in the record, and build the nearest state that the product allows.
- A test proves that the dashboard operation gives one application or more for each of the four marks, and that an agricultural loan has "does not apply" for Truth in Lending.

## Do not change

- The ten applications of step `g03-demo-portfolio-core`, but their clock times when the new files need room. The operations. Files outside `touches`. The `gate` command.

## Done when

- The portfolio holds 18 applications, and the two runs of the determinism test are equal.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
