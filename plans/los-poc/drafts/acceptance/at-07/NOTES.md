- The seed of s03 has no event and no determination. The fixture `seeded_rt` does not run start-up hooks, so the
  rule engine listener is not installed. Each test calls `los.rules.engine.run_rules` (the same call that the
  intake services make) to do "AR-07 runs".
- No service records EV-01 for an application that already exists (only `create_application` does, and it makes
  a new application). To start the DL-13 clock the test calls `los.workflow.events.record_event` with EV-01 at the
  seeded `received_at` (2027-02-24T14:00-06:00). This is the nearest existing function.
- The specification gives no date for "the third business day". The test asserts 2027-02-27 (Saturday), from
  CAL-3 as architecture section 10 describes REG-B: the stricter (earlier) of BD-G and BD-P. If
  `reg_b_business_days` follows the working answer to OI-04 (BD-G only) instead, the date is 2027-03-01, and the
  spec reading must be decided, not the test bent.
- The "unless" case changes both `use_of_proceeds` (purchase_dwelling) and `purpose_class`
  (personal_family_household) of s03-pa-1, so that it passes whether AR-07 reads only the use of proceeds or also
  the AR-01 class. Reg B 1002.13 does not depend on consumer purpose; if AR-07 is meant to ignore the purpose
  class, a stronger test would change only `use_of_proceeds`.
- The N-03 send test depends on `appraisal_notice_data` and the N-03 template rendering with the reference
  parameters; method `in_person` avoids the E-SIGN check.
