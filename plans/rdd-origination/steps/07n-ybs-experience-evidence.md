---
id: 07n-ybs-experience-evidence
status: done
depends_on: [07j-policy-adoption]
touches:
  - data/reference/attributes.d/a11-ybs-scope.csv
  - data/reference/attributes.d/rdd-ybs.csv
  - docs/data-dictionary.md
  - src/los/suite_data.py
  - src/los/services/facts.py
  - src/los/services/ybs_experience.py
  - tests/api/test_rdd_ybs_experience.py
  - tests/test_suite_projection.py
lane: none
gate: python3 scripts/dev.py test tests/api/test_rdd_ybs_experience.py tests/api/test_operation_roles.py tests/test_suite_projection.py && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_api_parity.py --docs
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T13:36:56Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Record a scoped farming experience range

Use the existing authorized fact and source document operations to
record a dated D06 experience range on the selected credit request
and proven primary natural-person obligor. Check both date endpoints,
authorized recorder, current application and request membership,
source document linkage and actual recording chronology. Retain the
original versions and reject mismatched or stale evidence. A record
that crosses the anniversary keeps both endpoints for later review.
Do not turn a year-only fact into an observed start or transfer age
or birth dates.

Use the separately named local `rdd-ybs.csv` attribute fragment. Keep
the sealed `a11-ybs-scope.csv` byte-identical to its released version.
Admit only the exact local fragment with the existing attribute header
rules. Exercise both the allowed fragment and the projection guard.

Prove the act through HTTP with the authenticated D06 adoption,
separate borrowers or requests, missing source, chronology, stale
versions and unauthorized role. This proof is a typed observation.
The snapshot and review mapping steps select eligible versions and
retain separate income, ownership and classification holds.
