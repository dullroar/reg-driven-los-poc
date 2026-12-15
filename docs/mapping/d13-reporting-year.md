# D13 reporting-year repeatability

`tests/api/test_d13_reporting_year.py` runs the real daily job twice against
explicitly authorized synthetic institution-year scopes. For the same
institution, 2025 and 2026 are separate reporter records and produce one
immutable year-end event each. A 2027 scope remains open because the actual
fixture clock is in 2027, even when the job is given a 2028 override. Unknown
and nonreporter scopes do not produce events. These are staff-attested fixture
states, not independent institution eligibility determinations.

The same test preserves a locked 2027Q1 register row and source lineage across
both job runs. Its annual draft contains the same one scoped row and FIG-95
cell as that locked quarter; the other quarters remain open, so a non-draft
request is refused. This proves the stated one-row reconciliation only. The
witness does not export the row, identifier, monitoring values or raw LAR.
A draft is not a filing, and an annual register's local checks are not
platform validation.

Year submission is separate from the job and register. The test records one
synthetic 2026 external-submission attestation and confirms that it remains
`attested_unverified`, does not affect 2025, is idempotent on exact replay,
and rejects a conflicting replacement. Neither the job nor that operation
sends or independently verifies a filing.

[12 CFR 1003.5(a)(1)](https://www.consumerfinance.gov/rules-policy/regulations/1003/2026-01-07/5/)
provides for annual submission by March 1 following the reporting year and a
separate quarterly obligation for institutions meeting the preceding-year
60,000 covered-loan-and-application threshold, excluding purchased covered
loans. The fixture does not establish either institution eligibility or that
quarterly threshold and does not establish a completed annual filing. The
existing native HMDA case has no institution-year submission fields, so this
evidence is not projected into the paired review and no reporting identifiers
or raw register data are added to the wire.

Run the local witness and existing lifecycle gates with:

```sh
python3 scripts/dev.py test tests/api/test_d13_reporting_year.py \
  tests/api/test_rdd_year_end.py tests/api/test_hmda_lar.py \
  tests/api/test_a12_hmda_completion.py -q
```
