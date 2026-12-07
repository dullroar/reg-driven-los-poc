---
id: d06-score-notices
status: pending
depends_on: [d04-scorecard]
touches:
  - data/reference/notices.csv
  - data/reference/deadline_rules/c06-deadlines-conditions.csv
  - src/los/notices/templates/N-12.txt.j2
  - src/los/notices/templates/N-13.txt.j2
  - src/los/notices/content.py
  - src/los/notices/render.py
  - src/los/deadlines/conditions.py
  - src/los/workflow/gates/g05_g07.py
  - tests/notices/test_n12_n13.py
  - tests/notices/test_render.py
  - tests/deadlines/test_conditions.py
  - tests/workflow/test_gates_g05_g07.py
  - tests/tools/test_trace.py
  - docs/spec/issues/d06-score-notices.md
  - docs/spec/issues/f01-review-rules-consumer-risk-pricing-gate.md
  - data/reference/system_tables.d/d06-score-notices.csv
  - tests/api/operation_roles.d/d06-score-notices.csv
  - tests/workflow/test_closing.py
  - tests/api/test_closing.py
  - tests/web/test_closing.py
  - src/los/operations/notices.py
  - src/los/services/disclosures.py
  - src/los/notices/send.py
  - src/los/reports/compliance_file.py
  - tests/api/test_score_notices.py
  - tests/services/test_disclosures.py
  - tests/reports/test_compliance_file.py
lane: none
gate: python3 scripts/dev.py test tests/notices tests/deadlines tests/workflow tests/acceptance tests/tools && python3 scripts/check_issues.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Add the risk-based pricing notice and the credit score disclosure, and check DL-30 at the closing gate

## The finding (F-17, medium)

Read `plans/role-pilot/reference/findings.md`, row F-17. When AR-18 applies, the duty DL-30 is met only by a plain event that a user records. No notice exists. Gate G-05 does not check DL-30, although revision 2 of the specification added it.

## Read first

- `plans/role-pilot/reference/reg-v-1022-72-74.txt`: the text of 12 CFR 1022.72 to 1022.74. Section 1022.73(a) gives the content of the risk-based pricing notice. Section 1022.74(d)(1)(ii) gives the content of the credit score disclosure for a loan that residential real property secures.
- Specification section 5, AR-18; section 7.2, DL-30 with its reading of revision 2; section 7.3, G-05; section 8 (the notices).
- `docs/spec/issues/f01-review-rules-consumer-risk-pricing-gate.md`.
- `data/reference/notices.csv`, one template in `src/los/notices/templates/`, `src/los/notices/content.py`, `src/los/notices/render.py`, `src/los/deadlines/conditions.py`, `src/los/workflow/gates/g05_g07.py`.

## Change

- Write the tests first.
- Add two notices. The specification has no ID for them. Use `N-12` (risk-based pricing notice) and `N-13` (credit score disclosure), and write the issue file that proposes the two IDs for the specification. If `python3 scripts/trace.py` refuses an ID that the specification does not hold, give the two rows of `data/reference/notices.csv` the specification ID `DL-30` in the way that the file allows, keep `N-12` and `N-13` as the template names, and say so in the issue file.
- The content of each notice holds each item that the regulation text lists, in plain words, with the values of the loan: the bureau with its address and telephone and the word "(fictional)", the score, its range, its date, the key factors, and the statements that the regulation demands. The notice is a summary for a demonstration. Say in its last line that it is not the model form of Appendix H.
- A notice needs a credit report that the pricing used (step `d03-report-use`). The preview refuses when no report is named, and says which fact is missing.
- AR-18 decides which of the two notices applies. The send of that notice records the event that DL-30 needs. Keep the rule of the specification: the event counts only after the approval was communicated.
- Gate G-05 blocks the closing when AR-18 applies and DL-30 is not met, as revision 2 says. A loan for which AR-18 does not apply is not blocked.
- Update the old issue file with what is built.

## Do not change

- The specification. The notices N-01 to N-11. Files outside `touches`. The `gate` command.

## Done when

- A test proves that a consumer home loan with a score that the pricing used cannot close before the credit score disclosure goes out, and can close after it.
- The system test passes. A loan with no credit report is not blocked.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
