# D16 exposure and lending-limit evidence

This local synthetic fixture records one borrower, one request and an existing
exposure through normal LOS operations. It uses the released March fixture base
of $200,000,000. The LOS `AR-15` determination reads the recorded exposure and
requested amount. The internal hold threshold is the project-selected 10% of
base; the dated native LLIM pack's direct-lender legal threshold is 15%. The
[Farm Credit Administration's regulation](https://www.fca.gov/template-fca/download/Handbook/Regulations.pdf#page=160)
describes the latter limit. These two thresholds are separate controls.

| Exposure including the new $1,000,000 commitment | AR-15 | Internal warning | Native LLIM limit |
| --- | --- | --- | --- |
| $20,000,000.00 | within | no | satisfied |
| $20,000,000.01 | within | yes | satisfied |
| $30,000,000.00 | within | yes | satisfied |
| $30,000,000.01 | over | yes | not satisfied |

`tests/api/test_d16_boundaries.py` retrieves the exact recorded exposure and
requested amount from the LOS API, checks AR-15's fact lineage and exact
arithmetic, and passes those same decimal values to the pinned native evaluator.
That native test **assumes a complete synthetic file**: a direct lender, the
aggregate exposure represented as an existing loan, and no other loans,
purchases, related borrowers, exclusions or special permission. Those are
fixture assumptions; the recorded LOS aggregate does not establish that
composition. This is an arithmetic comparison, not a joined production proof
or evidence of independent approval. No synthetic facts are added to an ordinary
review.

The ordinary `los.review.llim.limit_case` emits the authenticated dated base
and loan date only. It does not emit an exposure total or empty lists from the
absence of data. A complete, timely, request- and borrower-scoped financial
reconciliation is not represented by an existing typed LOS operation. The
smallest evidence act needed for a broader join would record an identified
finance/portfolio reconciliation and its as-of time, current source versions,
scoped obligations and commitments, purchases, related exposures, guarantee
coverage and any exclusions, with a total reconciled without double counting
the selected new transaction. Its document, signer and verification status
would need explicit support; a staff attestation or document identifier alone
would not establish an independent signed approval. No such act is fabricated
by this fixture.

The existing `guarantees.record` operation records an authenticated staff
attestation for a specific request, provider, protected party, source exposure
version and supporting document. It checks the coverage basis, dates and
signature basis, but is not a portfolio-completeness or independent document
verification operation. Repeating identical evidence is idempotent; stale,
missing or inconsistent evidence remains held, and conflicting overlapping
guarantee amounts are indeterminate. Existing API and AR-15 tests exercise
those cases separately.

To run the paired synthetic arithmetic test, set `RDD_D16_REVIEWER`,
`RDD_D16_REVIEWER_REVISION`, and `RDD_D16_REVIEWER_PYTHON` to a clean pinned
reviewer with the identical suite lock, then run
`python3 scripts/dev.py test tests/api/test_d16_boundaries.py -q`. Without
those variables the reviewer comparison tests skip; the LOS boundary tests
still run. This fixture does not extend the source or policy date window.
