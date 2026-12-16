---
id: 21b-poc-browser
status: done
depends_on: [21a-poc-proof]
touches:
  - scripts/verify_rdd_browser.py
  - test-cases/results/cycle-11-poc-browser.md
lane: none
gate: python3 scripts/dev.py run -- python scripts/verify_rdd_browser.py --check-record
requirements: [R3]
agent: operator
claimed_by: operator
claimed_at: "2026-12-14T15:07:25Z"
evidence: "Actual Chromium record and exact replay passed with both signed-in roles and no database writes."
---

# Reproduce the scoped officer and examiner browser views

Use both signed-in roles against a private loopback instance of the
existing LOS web app, with the same fixture and clean reviewer as the
scoped HTTP witness. Open each linked review and verify its role
heading and evidence visibility. Retain a stable record of the
checkout, fixture and browser probe. The wider five-person workflow
remains part of the original tour.

See the [browser record](../../../../test-cases/results/cycle-11-poc-browser.md)
for the same pinned reviewer and LOS witness hash.
