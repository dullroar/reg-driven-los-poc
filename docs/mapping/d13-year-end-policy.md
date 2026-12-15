# D13 synthetic institution-year job

The daily job reads `lender.d13.institution_year_job`, row
`d13-institution-year-job`, from the matched release. Its event-date selector
uses the year-end event's effective December 31, not the job's later execution
date or a future override. The row begins on 2027-03-03 and says to record the
first daily run after year end once per institution-year, effective at year
end. The reader supports that exact value; a missing, unmatched or changed row
holds creation and increments `hmda_year_policy_review` in the daily result.
Other daily work continues. A verified pre-adoption event date retains the
previous behavior; no later adoption is applied retroactively.
The existing event table does not retain the selected bundle or row ID, so an
event alone is not a persistent proof of which release was selected.

The job requires an explicitly attested synthetic reporter scope and does not
infer actual reporter eligibility. It creates no submission or acceptance.
The remaining D13 settings for reporter scope, quarterly and annual review,
partial exemption and draft content remain separate and held. The existing
register, annual draft and separate external submission attestation retain
their own controls. `tests/services/test_d13_setting.py` exercises the active,
changed, missing, pre-adoption and repeated-run paths; the D13 API tests cover
the normal job and its synthetic status.
