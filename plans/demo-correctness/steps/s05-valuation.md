---
id: s05-valuation
status: pending
depends_on: [s04-hmda-date]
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
gate: python3 scripts/dev.py test tests/deadlines tests/workflow tests/api tests/web -k 'waiver or appraisal or valuation' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Make waiver timing and copy evidence decide the closing gate

## Read first

- `plans/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("Appraisal received near closing").
- `plans/demo-correctness/reference/consumer-rule-corrections.md`, sections 3 and 5.
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, item 14.
- Specification section 7.2 (DL-13 to DL-16) and section 7.3 (G-05).

## Change

Enforce § 1002.14(a)(1) at G-05 using the waiver date, proposed closing date and the applicable business-day calendar. For a late clerical-only revision require evidence of the earlier timely copy, the nature of the revision and delivery by closing. A material revision cannot use that exception. Refuse unsupported waivers with an actionable reason. Preserve the separate HPML rule and the no-closing copy duty. Show prompt-delivery policy and legal timing separately. Preserve an actual late delivery as evidence.

For revision 3 item 14 add `valuation_copy_prompt_days` with default 0. Use the valuation completion date and the effective parameter version. Compare the actual delivery with that due date. Keep the missed status and show the due date and reason even after delivery. Test the default and a nonzero value.

## Done when

A waiver the day before closing does not clear an ordinary valuation. A timely waiver plus receipt by closing works. The documented clerical case works. A waiver for Reg B does not clear a covered HPML duty. A late policy target alone cannot make the dashboard declare a legal breach.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

- The existing emergency waiting-period waiver is for TRID. Do not use it for a Regulation B copy waiver. The engine now waives all DL-14 waits on any appraisal waiver event. Remove that shortcut. Evaluate the applicant's waiver and copy evidence against the proposed consummation date and again if the date changes.
- No typed act currently records the Regulation B waiver. Use the shared operation path to record the needed evidence. Keep N-03's existing path. Link copy evidence to the valuation version, recipient and delivery. A sent communication alone does not prove receipt. For a mailing, use the earlier of proven receipt and the applicable three-business-day presumption. A revised valuation alone does not prove that its changes are clerical.
- Use the `appraisal_required` detail of AR-05 for covered HPML appraisals, not HPML status alone. Keep the independent HPML wait and the applicable no-closing duties. Use `valuation_copy_prompt_days` effective on the completion date for the policy target. A missed policy target alone cannot cause a legal breach mark.
