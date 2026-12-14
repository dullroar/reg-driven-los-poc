---
id: 07f-setting-binding
status: done
depends_on: [07d-setting-reader]
touches:
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - tests/test_rdd_setting_reader.py
gate: python3 scripts/dev.py test tests/test_rdd_setting_reader.py tests/rules/test_base.py tests/rules/test_sources.py && python3 scripts/check_rule_reads.py
lane: none
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T02:40:25Z"
evidence: gate passed 2026-12-14 (driver-verified)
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

## Resume notes

`ctx.binding_status()` returns `legacy` only for an unbound database or a standalone source without a release interface. It returns `matched` when the active database lock matches the checkout, and `review` for a broken, orphaned, unavailable or mismatched binding. The status does not authenticate a setting; call `ctx.setting` and require its selected row separately.

The local exact gate passed 28 tests and the rule-read check found no problems. It covers live matched and unbound database states, an orphaned release, a wrong lock, unavailable binding evidence, incomplete source interfaces and a matched lock with tampered projection bytes. The lead must run the unchanged host gate before promotion.
