---
id: s06-score-duty
status: done
depends_on: [s05-valuation]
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
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T20:22:07Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Track notice duties by credit request and consumer

## Read first

- `plans/archive/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("Two consumers or two requests").
- `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, sections 7 and 8, and `plans/archive/role-pilot/reference/reg-v-1022-72-74.txt`.
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, items 1 to 3.
- Specification section 5 (AR-17, AR-18) and section 7.2 (DL-30).

## Change

Give each applicable DL-30 duty a request, a consumer and the applicable notice kind. A change of pricing or collateral must not let a previous send discharge a different duty. Reuse existing rows and reconstruct legacy evidence only where the match is unambiguous. Keep unmatched records visible for review. Implement s01 follow-ups 1–3 for the demonstrated notices, including idempotent re-evaluation.

## Done when

Two consumers on one request and a second request on the same application have independent duties. A repeated send or job cannot complete a sibling duty. The aggregate becomes met only after all applicable duties are satisfied.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

- 2026-12-09: A failing regression reproduced an unscoped event meeting DL-30. The repair binds each deadline to a request, consumer, notice kind and trigger event. It keeps an earlier completed duty when a material change opens a new one. An old communication can meet an unambiguous duty, but an event with no matching communication cannot. The application-to-party modeling limit and pricing basis are in [the issue record](../../../../docs/spec/issues/s06-score-duty-basis.md).
- The integrated focused run passed 375 tests across deadline, notice, decision, regime, closing and headless API paths. The unchanged 30-case system test passed, including scored approval and booking. The regressions check that one approval or send does not meet another request's duty and that an unchanged pricing row does not reopen the duty. The driver records the unchanged full gate separately.

## Resume notes

- Both `deadlines/conditions.py` and `deadlines/engine.py` can currently treat one application-wide send as proof. Fix the shared condition result as well as the stored rows. G-05, regimes and work lists must see the same aggregate.
- The existing notice event gives the notice and communication IDs. A communication gives a recipient but not the credit request. Recover a legacy match only when the request, consumer, notice kind and applicable act or version are unambiguous. In the ordinary single-borrower path, preserve legitimate prior proof. A repeated or unrelated act never completes a sibling duty.
