# D21 record-class retention scope

LOS computes a candidate disposal date per record; the report does not delete
records. `tests/test_d21_retention_scope.py` and the existing committee and
retention suites exercise these distinct scopes:

- `credit_review_file`: the lender's released D21 seven-year setting is
  selected at the actual final committee disposition. Missing or unobserved
  disposition, an invalid binding, an open review or an applicable hold keeps
  the record. Seven years is the synthetic lender policy, not a claim that the
  regulation sets a universal seven-year period.
- `ecoa_consumer`: the local class uses 25 months after notification. See
  [12 CFR 1002.12(b)](https://www.consumerfinance.gov/rules-policy/regulations/1002/2026-07-21/12/)
  for the applicable distinctions and extensions.
- `flood_form`: the documented loan-ownership period applies; see
  [12 CFR 614.4940(b)](https://www.law.cornell.edu/cfr/text/12/614.4940).
- `origination_snapshot`: the local project policy is loan life plus seven
  years. It is a distinct institutional floor, not the D21 committee period.

For the synthetic combined record, the committee disposition is March 3, 2027,
and loan ownership ends January 10, 2030. The loan-life institutional floor
therefore produces January 10, 2037, later than the other stated class dates.
An open review keeps the same record regardless of the computed floors. Other
existing tests cover a changed verified D21 value, missing/bad binding, future
committee evidence, an ECOA floor longer than the D21 date, and legal and
investigation holds. The disposal report test confirms that listing a due
synthetic document does not delete it.

The disposal report selects the released D21 advisory-only policy at the
report date. The verified pre-adoption range retains its historical report.
An unsupported active value or unavailable release leaves the candidate list
on review. The mutation test checks that the document database stays unchanged
through both the historical report and the held request.

The ownership event now must have been recorded by the review clock before it
can release a loan-life class. A backdated payoff entered in 2028 therefore
cannot release a record in a replay of December 2027. This is a visibility
check; the project does not independently verify a payoff or authorize purge.

The sealed review contract has no retention class, candidate disposal date,
loan-ownership end or retention-policy evidence fields. Its registered
comparisons cover selected BRR amounts, HPML principal, TRID/ECOA receipt,
ECOA decision date and HMDA rate spread; none is a D21 retention comparison.
A BRR committee decision is not itself an assertion about a record's class or
retention. No cross-repository retention comparison, matching proof or broad
compliance conclusion is claimed here.

Run the local checks with:

```sh
python3 scripts/dev.py test tests/test_d21_retention_scope.py \
  tests/test_rdd_retention_committee.py tests/test_retention.py -q
```
