- No service computes the presumed receipt of a mailed Closing Disclosure. EV-14 is recorded only by
  `record_closing_disclosure_receipt`, with the time that the caller gives. The mailed case computes the
  presumed day with `los.calendars.presumed_receipt(date, calendars)` (the same call that
  `los.deadlines.trid.receipt_day` uses), asserts that it is Fri 2027-03-12, then records the receipt with
  `basis="presumed"` at noon of that day. A later step could make the send of N-08-CD by mail record the
  presumed EV-14 automatically (CAL-2).
- The seed holds no determinations, so the test calls `run_rules` first and asserts AR-04 `covered` for
  `s01-cr-1`. Without determinations DL-05 would still apply (the engine reading of DT-1).
- `send_closing_disclosure` calls `los.notices.content.n08_cd_data`, which was not in the given code. The
  draft assumes that the s01 facts (amount, term, rate, APR, frequency) are enough for the summary sheet.
- The seeded runtime runs no start-up hooks and no discovery, so the test imports
  `los.workflow.gates.g05_g07` to register G-05. The gate check asserts only the timing blocker
  `G05_BEFORE_EARLIEST_CONSUMMATION_DATE`; other G-05 blockers are expected on this scenario and are ignored.
- 2027-03-09 to 2027-03-16 is before the change to daylight time in America/Chicago (2027-03-14 is a Sunday
  and only shifts the offset); the dates are read in the institution zone, so the shift has no effect.
