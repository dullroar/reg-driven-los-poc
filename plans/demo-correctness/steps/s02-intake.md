---
id: s02-intake
status: pending
depends_on: [s01-spec]
touches:
  - src/los/services/intake.py
  - src/los/web/routes
  - src/los/web/templates/applications
  - tests/services
  - tests/api/test_applications.py
  - tests/web
lane: none
gate: python3 scripts/dev.py test tests/api/test_applications.py tests/services tests/web -k 'complete or completeness'
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Stop an empty file from entering underwriting

## Change

At the shared mark-complete operation check the linked party and credit request. State each missing item. Exercise the four combinations through HTTP. Check the unchanged state, fact history, clocks and events after refusal. A file with both still follows the normal path. Keep the six-item TRID clock independent of this manual act.

## Done when

The API and the screen refuse the same empty file. The user sees which fact to add. Record the pre-fix 200/underwriting and the post-fix response.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
