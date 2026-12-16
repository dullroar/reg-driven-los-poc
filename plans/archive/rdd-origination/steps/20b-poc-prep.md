---
id: 20b-poc-prep
status: done
depends_on: [07n-ybs-experience-evidence, 07l-review-wire-v11]
touches:
  - data/review/rdd-apor-benchmarks.json
  - docs/README.md
  - docs/traceability.md
  - docs/rdd-issues.csv
  - docs/rdd-issues.json
  - docs/rdd-issues.md
  - docs/rdd-demo-assumptions.md
  - scripts/check_rdd_issues.py
  - scripts/verify_rdd_join.py
  - src/los/operations/compliance_review.py
  - src/los/review/client.py
  - src/los/review/contract.py
  - src/los/review/hpml.py
  - src/los/review/snapshot.py
  - src/los/review/ybs.py
  - src/los/api/app.py
  - src/los/web/deps.py
  - src/los/web/routes/applications.py
  - src/los/web/routes/compliance_file.py
  - src/los/web/templates/applications/show.html
  - src/los/web/templates/compliance_file/show.html
  - src/los/web/templates/compliance_file/independent_review.html
  - docs/api.md
  - docs/openapi.json
  - tests/tools/test_rdd_issues.py
  - tests/review/test_snapshot.py
  - tests/review/test_hpml_mapping.py
  - tests/review/test_ybs_mapping.py
  - tests/web/test_independent_review.py
  - tests/api/test_compliance_review.py
  - tests/api/operation_roles.d/rdd-review.csv
lane: none
gate: python3 scripts/dev.py test tests/tools/test_rdd_issues.py tests/review/test_snapshot.py tests/api/test_compliance_review.py && python3 scripts/dev.py run -- python scripts/check_rdd_issues.py && python3 scripts/check_api_parity.py --docs
requirements: [R2, R3, R5]
claimed_by: operator
claimed_at: "2026-12-14T15:07:25Z"
evidence: "Scoped merged regression passed 60 tests. All 63 issues accounted for and API parity passed."
---

# Verify LOS evidence and role access for the joined demonstration

Bind the selected application and request to protected native source
versions. Source each populated wire field and retain missing,
unsupported and distinct-scope results. Exercise authenticated role
boundaries and the read-only operation with an isolated synthetic
database. Account for all 63 native issue identities without moving
unsupported issues to a closed state.

The tested route scores no loan, emits separately validated
officer and examiner views, refuses caller role selection, and
detects unsupported sources and stale reads. The joined fixture
uses source-checked HPML terms and document-backed YBS experience.

Both source pages check the signed-in review role and officer
assignment before showing the review link. The direct endpoint still
enforces the same restrictions. The focused rerun includes the denied
application text check and both screen and API authorization tests.
