---
id: g08-audit
status: pending
depends_on: [g07-verify]
touches:
  - plans/los-poc/records/audit.md
lane: none
gate: test -s plans/los-poc/records/audit.md && grep -q "^approved-on:.20" plans/los-poc/records/audit.md
agent: operator
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Operator: read the product, run the demonstration, approve

The owner's audit. No agent may do this step or write this record.

## Action

- Read `plans/los-poc/records/verify.md`.
- Run the quick start of `README.md` and follow `docs/demo-script.md` in a browser.
- Read `docs/institution/decisions.md` and the diff of the specification against `main`. These carry your name when they are published.
- Read the usage report of the loop: `python3 <ralph-looper>/lib/report.py` on the ledger in the plan's work folder, and `docs/batch-waves.md`.
- Write `plans/los-poc/records/audit.md` with what you checked and what you want changed, and a line `approved-on: YYYY-MM-DD` when you approve. Commit it on the plan branch and start the loop again.
- Then open the pull request from the plan branch to `main`.

## Done when

- The record has the line `approved-on:` with a date.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
