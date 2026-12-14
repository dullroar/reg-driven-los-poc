---
id: 07f-setting-binding
status: pending
depends_on: [07d-setting-reader]
touches:
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - tests/test_rdd_setting_reader.py
gate: python3 scripts/dev.py test tests/test_rdd_setting_reader.py tests/rules/test_base.py tests/rules/test_sources.py && python3 scripts/check_rule_reads.py
lane: none
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Distinguish legacy sources from broken release bindings

Both prospective policy slices need to distinguish an unbound
historical source from an existing database binding that cannot be
verified. The current matched-release method and setting result both
return absence for these distinct cases.

Expose one shared typed binding status through the existing rule
context and database source. Preserve the existing match and setting
methods. Use the same verified database and checkout lock state for
an established match. An existing bad or unavailable binding stays
in review. Keep the legacy source behavior only where no binding
exists or a historical standalone rule source has no release
interface. A match still needs the selected row and actual file
verification before returning a value. Do not add a fallback policy.

Test the normal matched, unbound, lost, wrong-lock and tampered
settings cases using existing fixtures. Preserve current rule source
behavior and exact reader provenance. This step owns no domain rule.
