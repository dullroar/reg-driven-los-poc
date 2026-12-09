---
id: s01-spec
status: pending
depends_on: []
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/CHANGELOG.md
  - docs/spec/issues
  - docs/institution/decisions.md
  - plans/demo-correctness/records/source-review.md
lane: none
gate: python3 scripts/check_issues.py && python3 scripts/check_context.py
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Correct the rule text and the claims the demo makes

## Change

Use the review in plan.md. Check the effective text for the date of each case. Record the paragraph, source URL, effective date or edition, demo fact, expected result and current evidence. Amend AR-08, DL-32, DL-14/14a, AR-16, AR-17/18 and section 7.5 where the source or the scope label is wrong. § 1022.74(f) has prerequisites. A missing score alone does not qualify. Distinguish § 1022.74(b) adverse action from withdrawal without a grant. An institutional zero-day target is a policy warning, not a finding that federal law was violated. Retain the unresolved facts and the recorded owner decisions beside the correction.

## Done when

Each of the findings below has a named test case and an expected result. The source record identifies gaps that need a policy decision. No code or gist is changed in this step.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
