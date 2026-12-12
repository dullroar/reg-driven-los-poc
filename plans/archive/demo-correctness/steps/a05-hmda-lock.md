---
id: a05-hmda-lock
status: done
depends_on: [s12-fig-export]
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
gate: python3 scripts/dev.py test tests/workflow tests/api tests/reports -k 'g08 or lock' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T00:10:53Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Make the lock of the HMDA quarter read final actions correctly

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-4 and its working reading. `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, section 2 (action taken).
- Specification section 7.3, G-08, as step `a01-spec-decisions` wrote it.
- `docs/spec/issues/systest-o3-hmda-lock-pending-application.md`; system test case HP-05 in `test-cases/cases.py`; `data/seed/s09-hmda-home/application.csv`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- G-08 finds each final action of the quarter as the specification says.
- When the action facts and the workflow state of an application disagree, refuse the lock. The reason names the application and the disagreement. It is not `AR-08_MISSING`.
- When a final action has no AR-08 determination, refuse the lock. The reason names the application and the missing determination, and says which act makes it.
- Make the seed data agree with itself: the application `s09-app-1` has a state that fits its action facts.
- Change case HP-05 so that it proves the new behavior. Record the old and the new expected result.

## Done when

- The lock of a quarter with only consistent final actions passes.
- Each of the two refusals has a test of its reason text through the API.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- The two new HTTP refusal tests ran before the product change. The old code reported the workflow disagreement as missing AR-08. For a consistent action with no AR-08 decision, it omitted the next act.
- HP-05 used to allow any lock refusal if the blocker did not name the HP-01 loan. The revised case expects the named seed refusal, resolves the seed determination and monitoring record, checks both valid rows, locks the quarter and proves a rebuild is not possible after lock. An otherwise consistent resolved application still needs its applicable register row or documented exclusion.
- The status check is product policy D-4. It does not select a date on behalf of the institution, rewrite a locked row, or change the FIG draft and filing review rules.

## Resume notes

(none)
