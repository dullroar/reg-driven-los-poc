---
id: 06a-baseline
status: done
depends_on: [06-pricing]
touches:
  - src/los/rules/ar05_hpml.py
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - tests/rules/test_ar05.py
  - tests/api/test_rdd_pricing.py
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar05.py tests/api/test_rdd_pricing.py tests/api/test_hpml_pending_appraisal.py tests/workflow/test_hpml_closing_evidence.py && python3 scripts/check_api_parity.py --docs && python3 scripts/check_rule_reads.py
requirements: [R2]
claimed_by: codex cli-default
claimed_at: "2026-12-14T01:20:24Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Validate the national pricing threshold against the matched release

The 06-pricing gate passed. Subsequent review found that AR-05 reads the
local annual national baseline before checking the release binding.
An inflated old row can bypass county evidence even when the database
and checkout report the same release lock.

Use the matched release to verify the selected national one-unit
baseline for the actual year and effective date before it can classify a
first lien. A current case with missing, stale or conflicting national
evidence must remain indeterminate. Preserve the independent high-cost
branch and supported legacy behavior for fixtures without a suite
release. Reuse the rules reader and existing release evidence mechanisms.

Exercise a populated release-bound database with a mismatched national
baseline. Show that a principal above the real baseline stays
indeterminate with missing county proof. Also verify equality, a normal
below-baseline result, and the supported above-baseline paths. Preserve
the 06-pricing gate and the existing assertions.

## Resume notes

None yet.
