---
id: s07-score-notice
status: done
depends_on: [s06-score-duty]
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
claimed_at: "2026-12-09T20:47:54Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Send the right notice to each consumer

## Read first

- `plans/archive/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("Two consumers or two requests").
- `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, sections 7 and 8, and `plans/archive/role-pilot/reference/reg-v-1022-72-74.txt`.
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, items 3 to 5, 10 and 17.
- Specification section 8 (the notices).

## Change

Implement s01 items 3–5, 10 and 17 against §§ 1022.73–.75 and 15 USC 1681m(a). Separate score-bearing pricing notices by recipient. A joint score-free pricing notice requires a shared address and both names. Give each consumer a separate exception disclosure. Test the § 1022.74(f) prerequisites, including whether a score came from another agency. Use the correct § 609(g) timing for (d) and the distinct (f) timing. Reconcile reports named by the decision with legacy flags without disclosing another consumer's scores. If provenance is ambiguous, flag review before producing a misleading notice.

## Done when

Use two consumers, two different scores and one score-unavailable case. Compare each stored communication and receipt with the person, request and time. Exercise an adverse decision using a report plus a second flagged report. Test send, retry and preview. The ordinary single-borrower walk still works.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

- 2026-12-09: Adverse action uses the decision-named reports and the true legacy flags. The decision records score use separately. Each recipient receives their own report and score content. A copy receipt records that receipt without starting the original recipient's review clock.
- Individual pricing notices and the same-address, score-free joint notice use known request and consumer evidence. The residential combined notice and the unavailable-score disclosure follow different timing rules. Evidence that agrees with neither route stays open for review. The [issue record](../../../../docs/spec/issues/s07-score-evidence-limits.md) records the remaining demo limits.
- Native focused and system checks covered preview, delivery, retry, distinct recipients and clocks, including a scored approval and denial. The 30-case run passed with 1,124 local API calls. The driver records the full gate separately.

## Resume notes

- The current N-01 builder can send one shared text to several recipients. Do not put different people's scores into a shared text. Group the used reports by their owner and build each recipient's content separately. Preserve the owner-approved union of decision-listed and flagged reports without treating a report flag as proof that any score was used.
- The current pricing builder requires a terms-named report and score. Model the separate ordinary pricing notice, applicable exceptions, and adverse-action case. Record the § 1022.74(f) prerequisites independently. Keep the § 609(g) delivery time for (d) distinct from approval communication and from the time rule for (f). Missing evidence goes to review, not to a presumed exception.
- The [official form and timing rule](https://www.consumerfinance.gov/rules-policy/regulations/1022/74/#74-d-2) permits one combined delivery of the § 609(g) and (d) disclosures. Prove the applicable combined content and the actual consumer, request and send. Do not treat an unqualified N-13 ID as proof of both. The score-distribution example remains clearly labeled as simulated.
- The [separate rule for (f)](https://www.consumerfinance.gov/rules-policy/regulations/1022/74/#74-f) starts from the score request and still requires the evidence of nonavailability and no score obtained from another agency. Do not encode a fixed number of days for reasonable practicability. Step `s08-rights` implements post-decision DL-30 closure for the adverse-action exception. Step `a03-denied-rows` extends that mechanism to seven other deadlines.
