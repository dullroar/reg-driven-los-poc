---
id: a12-completion-events
status: done
depends_on: [a11-ybs-delegation]
touches:
  - src/los
  - data/reference
  - data/seed
  - data/demo
  - tests
  - test-cases
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - docs/glossary.md
lane: none
gate: python3 scripts/dev.py test tests/deadlines tests/api -k 'completion or evaluator' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T04:00:05Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Add the events and acts that complete seven deadline rows

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-9.
- Specification sections 6.2 and 7.2, as step `a02-spec-followups` wrote them.
- `docs/spec/issues/f03-review-deadlines-completion-evidence.md` and `docs/spec/issues/f03-review-deadlines-review-events.md`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- For each of DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-31 and DL-32, add the event and the operation that records the act. The act meets the row. A late act leaves the row `missed` and keeps the date.
- Add the event `evaluator_list_received` for DL-23.
- Add the roles of each new operation in `tests/api/operation_roles.d/a12-completion-events.csv`.
- Each act shows on the screen of the role that does it. Use an existing page.
- Update the two issue files.

## Done when

- Each of the eight rows has a test of the on-time act and of the late act through the API.
- No row of these eight shows as missed only because the product has no way to record the act.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- Independent source review verified separate refund and corrected-disclosure acts and the settlement-information clock, the separate notice/request and copy-delivery duties, and exact filing and evaluator evidence. A list send does not establish receipt, and selecting an evaluator does not establish a written contract. [CFPB §1026.19](https://www.consumerfinance.gov/rules-policy/regulations/1026/19/#19-f-2-iii), [§1002.9](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#9-a-2-ii), [§1002.14](https://www.consumerfinance.gov/rules-policy/regulations/1002/14/#14-a-1), [§1026.35](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/#35-c-6-ii), [12 CFR §617.7310(d)](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/pdf/CFR-2025-title12-vol7-sec617-7310.pdf).
- DL-31 no longer treats EV-10 alone as the final action. It opens a request-scoped occurrence from the reporting action recorded by the product and retains the actual register row as proof. Annual submission is an independently recorded external act. Its institution-year evidence is retained once and projected only to real matching annual deadlines. No operation transmits a filing. [CFPB §1003.4(f)](https://www.consumerfinance.gov/rules-policy/regulations/1003/4/#4-f), [§1003.5(a)(1)](https://www.consumerfinance.gov/rules-policy/regulations/1003/5/#5-a-1-i).

## Resume notes

(none)
