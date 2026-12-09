---
id: d06-score-notices
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-08T00:31:17Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Add the risk-based pricing notice and the credit score disclosure, and check DL-30 at the closing gate

## The finding (F-17, medium)

Read `plans/archive/role-pilot/reference/findings.md`, row F-17. When AR-18 applies, the duty DL-30 is met only by a plain event that a user records. No notice exists. Gate G-05 does not check DL-30, although revision 2 of the specification added it.

## Read first

- `plans/archive/role-pilot/reference/reg-v-1022-72-74.txt`: the text of 12 CFR 1022.72 to 1022.74. Section 1022.73(a) gives the content of the risk-based pricing notice. Section 1022.74(d)(1)(ii) gives the content of the credit score disclosure for a loan that residential real property secures.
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

Done on 2026-12-07 (attempt 2). The resume notes below are history.

Gate parts, each run on 2026-12-07:

- `python3 scripts/dev.py test tests/notices tests/deadlines tests/workflow tests/acceptance tests/tools`: 669 passed.
- `python3 scripts/check_issues.py`: 84 files, 0 problems.
- `python3 scripts/trace.py coverage --strict`: 129 of 129 done.
- `python3 scripts/trace.py reqs --strict`: 194 done, 31 deferred.
- `python3 test-cases/run.py`: 23 of 23 cases passed.
- `python3 scripts/dev.py check`: lint, format and 2597 tests passed.

Decisions that later steps need:

- The operations `notices.preview` and `notices.send` take `N-12` and `N-13`. No new operation and no new role.
- The recipient of `N-12` and `N-13` is the person whose score the notice prints, not the designated recipient. No other party gets a copy. The screen of the notices lists each party, so a user can select a wrong one and gets a clear refusal.
- A demonstration loan that uses a score (step `g03-demo-portfolio-core`) needs the send of the notice after the approval is communicated. Else G-05 blocks the closing.
- A test or a fixture that closes a loan needs an AR-18 determination. With none, DL-30 applies (DT-1).
- Open limits are in `docs/spec/issues/d06-score-notices.md`: a second consumer, and an application with two or more credit requests.

## Resume notes

State on 2026-12-07: partial. The gate does not pass. The orchestrator must add files to `touches`.

### Built

- Notices N-12 and N-13: rows in `notices.csv`, templates, `n12_data` and `n13_data` in `content.py`, and `tests/notices/test_n12_n13.py`.
- G-05 checks DL-30. The gate also reads the row `DL-30 score` (`_duty_blocker`).
- The two issue files.

### Checks on 2026-12-07

- Pass: `python3 test-cases/run.py` (23 of 23), `scripts/check_issues.py`, `scripts/trace.py coverage --strict`, `scripts/trace.py reqs --strict`, `scripts/check_context.py`, lint and format.
- Fail: `python3 scripts/dev.py check`. 33 tests fail, all in three files outside `touches`.

### Need 1: three test files

- `tests/workflow/test_closing.py`, `tests/api/test_closing.py`, `tests/web/test_closing.py`.
- Their fixtures write determinations by hand and write none for AR-18. With no determination, DL-30 applies (DT-1), so G-05 blocks.
- Probable repair, not tried: add `_determine(rt, "AR-18", REQUEST, "not_applicable")` to each fixture, as in `tests/workflow/test_gates_g05_g07.py`.
- Do not make G-05 pass a loan with no AR-18 determination. That weakens DT-1.

### Need 2: the operations (no client can preview or send N-12 or N-13 yet)

- `src/los/operations/notices.py`: add N-12 and N-13 to `NOTICES`, with the stop event `risk_based_pricing_notice_sent`.
- `src/los/services/disclosures.py`: add one send function for each. Refuse the method `oral` for N-13 (12 CFR 1022.74(d)(2)(iv)).
- `src/los/notices/send.py`: add `"N-12": "DL-30"` and `"N-13": "DL-30 score"` to `APPLICABILITY_ROWS`. Without this, `notices.applicable` lists both notices.
- A test in `tests/api/` with `pytest.mark.operation` for preview and send, also the refusal with no named report.
- Consider `src/los/reports/compliance_file.py`: add N-12 and N-13 to `NOTICE_REGIMES` with `fcra`.
- Check that no step in parallel touches these files.

### After the two needs

Run the gate. Then write the record and update the last paragraph of the f01 issue file.

### Orchestrator decision, 2026-12-07 (after attempt 1)

The files of both needs are in `touches` now. Step `t06-screens-closing` now runs after this step, because it also changes `tests/web/test_closing.py`.

1. **Need 1.** Repair the three closing fixtures so that they record what a real closing has: an AR-18 determination (as in `tests/workflow/test_gates_g05_g07.py`). Do not make G-05 pass a loan with no AR-18 determination, and do not remove or weaken an assertion.
2. **Need 2.** Do it as attempt 1 wrote: N-12 and N-13 in `NOTICES` with the stop event; one send function for each in `disclosures.py` (N-13 refuses the method `oral`, 12 CFR 1022.74(d)(2)(iv)); the two rows in `APPLICABILITY_ROWS`; `fcra` in `NOTICE_REGIMES` of the compliance file. Prove preview, send and the refusals with tests in the new file `tests/api/test_score_notices.py` that carry `pytest.mark.operation`, and in `tests/services/test_disclosures.py` and `tests/reports/test_compliance_file.py` where they fit.
3. If an operation names roles, add them in `tests/api/operation_roles.d/d06-score-notices.csv`. Then run the gate.
