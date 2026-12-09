---
id: s10-screens
status: pending
depends_on: [s09-flood]
touches:
  - src/los/web
  - src/los/operations
  - src/los/reports
  - tests/web
  - tests/api
  - docs/job-aids/walks
  - docs/job-aids/images
  - docs/job-aids
  - data/reference
lane: none
gate: python3 scripts/dev.py test tests/web tests/api/test_regimes.py && python3 scripts/check_api_parity.py
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Show the institution's local time and give a usable path from a mark

## Change

Format every visible instant in the institution zone, including the header, history, notices, reports and form defaults. Reuse the existing zone contract through the permitted layer. Keep date-only deadlines and birth dates as calendar dates. Keep the offset in machine records. Label the time zone where needed, including the repeated hour. Put the selected loan's reason, missing fact and responsible role within reach of the mark. Link the cited paragraph to its official text. Preserve the existing matrix, role permissions, shapes and text. Use a short scope label for green marks and simulated documents.

For revision 3 item 16 inventory displayed citations on the dashboard, rationales, deadlines and trace pages. Test that each link resolves to the correct section or paragraph on an official host. Use local mapping tests in CI and record a separate live link check.

## Done when

The same instant as Z and as an offset displays the same hour and date across midnight, summer, winter and a DST fold. Test a date-only input. Use a 1280-wide desktop and keyboard only to follow one red mark through its reason, its authority and the next action or role. The examiner can read the same evidence.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
