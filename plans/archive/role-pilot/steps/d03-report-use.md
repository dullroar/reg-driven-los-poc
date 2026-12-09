---
id: d03-report-use
status: done
depends_on: [d01-bureau, c04-application-number]
touches:
  - data/reference/attributes.d/d03-report-use.csv
  - src/los/workflow/decision.py
  - src/los/services/decision.py
  - src/los/services/pricing.py
  - src/los/operations/decisions.py
  - src/los/rules/ar17_fcra_adverse_action.py
  - src/los/rules/ar18_risk_based_pricing.py
  - src/los/notices/render.py
  - tests/rules/test_ar17.py
  - tests/rules/test_ar18.py
  - tests/services/test_decision.py
  - tests/services/test_pricing.py
  - tests/api/test_decisions.py
  - tests/notices/test_n01_n03.py
  - tests/test_catalog.py
  - docs/spec/issues/d03-report-use.md
  - docs/spec/issues/f01-review-rules-consumer-report-use.md
  - data/reference/system_tables.d/d03-report-use.csv
  - tests/api/operation_roles.d/d03-report-use.csv
lane: none
gate: python3 scripts/dev.py test tests/rules tests/services tests/api tests/notices tests/acceptance && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T22:50:27Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Record which credit report a decision and a pricing used, and make AR-17 and AR-18 read it

## Why

AR-17 and AR-18 read two flags on the credit report of a party: `used_in_decision` and `used_in_pricing`. A flag on the report does not say which decision or which pricing used it. The issue `f01-review-rules-consumer-report-use.md` names the target: record the use against the decision and against the terms. The scored decision of step `d04-scorecard` needs that record.

## Read first

- Specification section 5, AR-17 and AR-18, with the reading of revision 2 on the use of a report.
- `docs/spec/issues/f01-review-rules-consumer-report-use.md` and the lines on AR-17 and AR-18 in `docs/spec/issues/g01-spec-revision-2-code-followups.md`.
- `src/los/rules/ar17_fcra_adverse_action.py`, `src/los/rules/ar18_risk_based_pricing.py`, `src/los/notices/render.py` (the function that makes the consumer report content of N-01).
- `src/los/workflow/decision.py`, `src/los/services/decision.py`, `src/los/services/pricing.py`, `src/los/operations/decisions.py`.

## Change

- Write the tests first.
- Add attributes in `data/reference/attributes.d/d03-report-use.csv`: on `credit_decision`, the list of the credit reports and scores that the decision used; on `pricing_terms`, the credit report and score that the pricing used. Give each one its requirement IDs (173, 174).
- `decisions.record` takes an optional list of the credit report IDs that the decision used. The service stores it on the decision, and sets `used_in_decision` to `Y` on each such report. A decision that names no report and has a report on file with the flag `Unknown` keeps the reading of today: the more restrictive one.
- The pricing service takes the credit report that the pricing used, in the terms that the caller gives, and stores it. Do not change `src/los/operations/applications.py`. If the pricing operation cannot carry the value, write the need under "Resume notes" and build the decision part.
- AR-17 reads the reports of the decision when the decision names them. If the decision names none, it reads the flags as today. AR-18 does the same for the pricing.
- The notice N-01 prints the scores that the decision used, not each score of each report.
- Update the old issue file with what is built. Write the new issue file for each reading that the specification does not give.

## Do not change

- The outcomes that AR-17 and AR-18 can give. The specification. Files outside `touches`. The `gate` command.

## Done when

- A test proves that a decision with two reports on file and one report named gives N-01 with the one score.
- The gate passes.

## Record

2026-12-07. Done. Each command of the gate passed, run one at a time:

- `python3 scripts/dev.py test tests/rules tests/services tests/api tests/notices tests/acceptance`: 1238 passed.
- `check_catalog.py`, `check_parameters.py`, `check_rule_reads.py`, `check_issues.py`: 0 problems.
- `trace.py coverage --strict`: 129 of 129 done. `trace.py reqs --strict`: 194 done, 31 deferred.
- `python3 test-cases/run.py`: 23 of 23 cases passed.
- `python3 scripts/dev.py check`: lint passed, 2281 tests passed.

What later steps need:

- `decisions.record` takes `credit_report_ids` (a list). `decisions.get` gives `credit_reports_used`, a list of `{"credit_report_id", "credit_score_ids"}`. The service argument has the same name, so `d04-scorecard` can pass it through `services.decision.decide`.
- `applications.price` carries `used_credit_report_id` and `used_credit_score_id` in `terms`. No change to `operations/applications.py` was necessary. A report with one score needs no score in the call.
- `d06-score-notices`: a report with no score keeps the score ID of an earlier call on the terms row. Check that the score is a score of the named report.
- AR-17 and AR-18 are at rule version 2. AR-17 details have `decision_ids` when a decision names its reports.
- `d05-decision-screen-scored` and the entry forms: no screen sends `credit_report_ids` yet. The pricing form can show the two new pricing attributes as plain ID fields.
- `v02-sync-and-walk`: the new body field, result field and attributes are not yet in the generated documents.
- Readings that the specification does not give: `docs/spec/issues/d03-report-use.md`.
- No table or column and no operation is new, so there is no `system_tables.d` or `operation_roles.d` file.

## Resume notes

(none)
