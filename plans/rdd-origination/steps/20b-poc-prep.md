---
id: 20b-poc-prep
status: pending
depends_on: [07n-ybs-experience-evidence, 07l-review-wire-v11]
touches:
  - data/review/**
  - docs/rdd-issues.*
  - docs/rdd-demo-assumptions.md
  - scripts/check_rdd_issues.py
  - scripts/verify_rdd_join.py
  - src/los/operations/compliance_review.py
  - src/los/review/**
  - src/los/api/app.py
  - src/los/web/**
  - docs/api.md
  - docs/openapi.json
  - tests/tools/test_rdd_issues.py
  - tests/review/**
  - tests/api/test_compliance_review.py
  - tests/api/operation_roles.d/rdd-review.csv
lane: none
gate: python3 scripts/dev.py test tests/tools/test_rdd_issues.py tests/review/test_snapshot.py tests/api/test_compliance_review.py && python3 scripts/dev.py run -- python scripts/check_rdd_issues.py && python3 scripts/check_api_parity.py --docs
requirements: [R2, R3, R5]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Verify LOS evidence and role access for the joined demonstration

Bind the selected application and request to protected native source
versions. Source each populated wire field and retain missing,
unsupported and distinct-scope results. Exercise authenticated role
boundaries and the read-only operation with an isolated synthetic
database. Account for all 63 native issue identities without moving
unsupported issues to a closed state.
