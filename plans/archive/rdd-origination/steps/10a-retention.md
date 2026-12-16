---
id: 10a-retention
status: done
depends_on: [07j-policy-adoption]
touches:
  - src/los/retention.py
  - tests/test_rdd_retention_committee.py
lane: none
gate: python3 scripts/dev.py test tests/test_rdd_retention_committee.py tests/test_retention.py
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T03:32:59Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Select retention policy at final committee disposition

Extract the independently verifiable credit-review file portion of
[10-controls](10-controls.md). That step keeps its original strict gate,
reader inventory reconciliation and full D21 class acceptance.

Read `lender.d21.committee_disposition_years` from the authenticated
local release using the actual dated `committee_decision_made` event.
The native credit-review file keeps its recorded final disposition
anchor. Keep its pre-adoption calculation when the verified schedule
proves that date precedes adoption. Preserve standalone historical use
and keep records with missing or unverified current evidence. Use the
existing retention report and event recording paths. Preserve separate
ownership-end triggers, longest legal floors, open holds and review
windows. The proof of concept keeps its existing no-purge behavior.

Exercise the native retention calculation with real recorded event and
binding data, including before and on adoption, missing evidence or
binding mismatch, and the applicable holds. Reproduce the protected
retention suite without changing its assertions. Use an isolated
verified synthetic policy mutation to demonstrate the changed disposal
date and confirm separate ownership-end periods stay intact. Record
the selected version and exact evidence in the step notes for the
control integration owner.

## Evidence

The exact gate passed 31 tests on candidate `d397258c68e6`. The
recorded committee disposition selects `d21-committee-disposition-years`,
seven years beginning March 3, 2027. A verified synthetic policy
mutation changed the disposal date from March 3, 2034 to March 3, 2035
while the independent loan ownership period retained January 10, 2037.
Cases cover the older calculation, the adoption boundary, representable
dates, missing events, invalid binding, future recording, changed local
trigger or unit, and legal and operational holds.
