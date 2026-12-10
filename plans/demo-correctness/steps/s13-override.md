---
id: s13-override
status: done
depends_on: [a06-register-lineage]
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
gate: python3 scripts/dev.py test tests/api tests/services tests/web tests/rules -k override && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T00:56:50Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Let a second reviewer refuse an override and retain the decision

## Read first

- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, item 13.
- `docs/spec/issues/k01-walk-findings-override-refusal.md`.
- Specification section 3.9 and section 10 (IC-2).

## Change

Implement item 13 at the shared operation first. Only a different user with the approver or compliance role can refuse a pending request. Require a reason and record who decided and when. Preserve the original request and determination. Update the work list and history. Guard approval and refusal against concurrent or repeated transitions. Use the existing review page for the act.

## Done when

API and screen both enforce role and separation of duties. On refusal the effective outcome stays unchanged, the request leaves pending work and its full history remains. Retrying or racing approval against refusal cannot both win. An examiner can read the reason.

## Record

Record the gate, result and date. If work stops, record the remaining work below.

- Override review and the rule-resolution task are distinct. Refusal ends pending review of that request, but does not close the task or change the rule outcome. An earlier approved override remains in effect.
- Approval and refusal compete for one pending request. A refusal has its own immutable record and keeps the original request and determination. Both the API and the review screen use the same decision operation.
- Two HTTP tests overlap separate connections with the winning decision still uncommitted. Each act wins in one test. The loser receives a control refusal, and only a winning approval closes the open rule task.
- The first full gate found that the new operation was absent from the independent role matrix. The new matrix fragment declares Approver and Compliance Specialist as specified. The matrix assertion and all older entries are unchanged.
- This is the institution's decision in specification sections 3.9 and 7.4. The regulatory authority status of that decision is unchanged.

## Resume notes

(none)
