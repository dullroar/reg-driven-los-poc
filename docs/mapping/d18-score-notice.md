# D18 score-notice scope

LOS stores score-notice basis as a staff-attested event for one application,
request and individual. The `n12_no_score` route records report use without
asserting score use; `n12_score` requires explicit selected-score evidence.
An existing score or a report alone is not proof that a score was used. The
basis identifies a route, not notice delivery or independent verification of
the source.

The FCRA projection carries a complete known individual borrower roster only
for an application with exactly one request and unambiguous individual links.
Each consumer gets a request-scoped opaque reference. A positive
`notice_received` is carried only when the current consumer duty has a
matching qualifying send and a separately recorded actual receipt for that
exact communication, both visible at the review time. A missing, presumed,
ambiguous or wrong-recipient receipt is omitted rather than asserted false.
The receipt's local event date selects the authenticated
`lender.d18.each_consumer_delivery` policy row `d18-each-consumer-delivery`.
An active row must have the supported value, `evidence of delivery to each
consumer`; a verified pre-adoption receipt retains the historical path. A
changed or unavailable row withholds the positive assertion without deleting
the underlying receipt or the consumer roster. This guard neither creates a
legal delivery duty nor establishes any other D18 setting.
The two-consumer synthetic witness records a report-only route for one person
and an explicit score-use route for the other; one matching send and actual
receipt produces one positive receipt and leaves the sibling unknown. Neither
raw credit reports, credit scores, names, source report identifiers nor score
identifiers enter the wire. The test sets a synthetic AR-18 determination to
exercise these event routes; it does not independently establish the original
pricing determination or a legal obligation to send either notice.

The matching send checks request, consumer, duty, route and timing against the
existing LOS controls. It does not by itself independently verify the notice's
content or the actual-receipt attestation. [12 CFR 1022.74(d)](https://www.consumerfinance.gov/rules-policy/regulations/1022/2026-01-01/74/)
contains the residential score-disclosure exception and timing requirements;
[12 CFR 1022.75](https://www.consumerfinance.gov/rules-policy/regulations/1022/2024-01-01/75/)
addresses separate notices for multiple consumers. This witness is not a
finding that every disclosure requirement was satisfied.

The existing native FCRA wire has only global report-use and score-use fields,
not separate per-consumer use facts, and no per-person notice date or content
proof. Those values remain unasserted. The pinned reviewer validates the
synthetic request, but its March FCRA diagnostic is booked-stage only: the
selected decision-stage example is unavailable with
`native_evaluation_failed`. Thus there is no paired native delivery or timing
finding for this witness. A broader join needs a reviewed per-consumer wire
contract and a source-bound notice-content/timing interpretation, as well as a
supported dated native route; it must retain the unobserved sibling as unknown.

Run `python3 scripts/dev.py test tests/review/test_d18_score_receipts.py -q`.
Set `RDD_D18_REVIEWER`, `RDD_D18_REVIEWER_REVISION`, and
`RDD_D18_REVIEWER_PYTHON` to a clean pinned reviewer with the same suite lock
to additionally verify the reviewer wire and the decision-stage hold.
