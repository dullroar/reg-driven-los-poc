---
id: 07j-policy-adoption
status: done
depends_on: [07f-setting-binding]
touches:
  - src/los/suite_data.py
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - tests/test_rdd_setting_reader.py
gate: python3 scripts/dev.py test tests/test_rdd_setting_reader.py tests/rules/test_base.py tests/rules/test_sources.py && python3 scripts/check_rule_reads.py
lane: none
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T03:12:06Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Verify pre-adoption policy dates without assuming missing rows

Policy readers need to distinguish an authenticated date before a
policy's first adopted row from an unknown, missing or expired
row. The existing dated selection returns absence in all cases.
Using that absence as historical authority can clear a hold
required by an active release.

Provide one small trusted schedule query for an admitted LOS
lender-policy key. Reuse the active binding, exact checked bytes,
native type, unit and selector validation. Return an explicit
before-adoption decision only when the verified schedule proves it.
An overlapping, unknown, prior conflicting, gapped after adoption,
missing, mismatched or tampered input must stay review. Keep
selected row identity available and preserve existing readers.
No domain rule or default is added here.

Verify actual dates around the D24 adoption row, an unverified or
wrong consumer, a gap or unavailable schedule, and post-verification
tampering. Leave application inception, request lineage, legal
scope and operational gate selection with their callers.
