---
id: s05-valuation
status: done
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
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T20:04:33Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Make waiver timing and copy evidence decide the closing gate

## Read first

- `plans/archive/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("Appraisal received near closing").
- `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, sections 3 and 5.
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, item 14.
- Specification section 7.2 (DL-13 to DL-16) and section 7.3 (G-05).

## Change

Enforce § 1002.14(a)(1) at G-05 using the waiver date, proposed closing date and the applicable business-day calendar. For a late clerical-only revision require evidence of the earlier timely copy, the nature of the revision and delivery by closing. A material revision cannot use that exception. Refuse unsupported waivers with an actionable reason. Preserve the separate HPML rule and the no-closing copy duty. Show prompt-delivery policy and legal timing separately. Preserve an actual late delivery as evidence.

For revision 3 item 14 add `valuation_copy_prompt_days` with default 0. Use the valuation completion date and the effective parameter version. Compare the actual delivery with that due date. Keep the missed status and show the due date and reason even after delivery. Test the default and a nonzero value.

## Done when

A waiver the day before closing does not clear an ordinary valuation. A timely waiver plus receipt by closing works. The documented clerical case works. A waiver for Reg B does not clear a covered HPML duty. A late policy target alone cannot make the dashboard declare a legal breach.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

- On 2026-12-09, reviewed the evidence recorder, the closing-date check and the two calendar paths. An eligible ordinary waiver needs the lead time. A late clerical waiver names one version and needs timely delivery of the prior copy. Covered HPML appraisals keep their own timing. The 30-day Regulation B row for a loan that will not close requires a documented applicant waiver.
- The demo recipient selector prefers a sole primary applicant, then a sole lead, then the designated recipient when there is one. The latter choices are a conservative institution reading when primary status is not clear, not a general legal test. The gate uses the proposed closing date. The same-day policy target is class O, and a test confirms that a missed policy target does not cause an ECOA breach mark.
- The final focused deadline, workflow and report selection passed 147 tests. Formatting, static checks and the generated API documents were checked during the step. The worker sandbox did not complete its HTTP probe. Ralph runs the full unchanged gate on the final candidate.

## Resume notes

- The existing emergency waiting-period waiver is for TRID. Do not use it for a Regulation B copy waiver. The engine now waives all DL-14 waits on any appraisal waiver event. Remove that shortcut. Evaluate the applicant's waiver and copy evidence against the proposed consummation date and again if the date changes.
- No typed act currently records the Regulation B waiver. Use the shared operation path to record the needed evidence. Keep N-03's existing path. Link copy evidence to the valuation version, recipient and delivery. A sent communication alone does not prove receipt. For a mailing, use the earlier of proven receipt and the applicable three-business-day presumption. A revised valuation alone does not prove that its changes are clerical.
- Use the `appraisal_required` detail of AR-05 for covered HPML appraisals, not HPML status alone. Keep the independent HPML wait and the applicable no-closing duties. Use `valuation_copy_prompt_days` effective on the completion date for the policy target. A missed policy target alone cannot cause a legal breach mark.
