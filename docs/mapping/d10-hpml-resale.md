# D10 HPML price and source scope

The fixed-30-year HPML projection requires one selected request, linked
principal dwelling, booked loan, exact executed principal, recorded APR and a
separately acquired and authenticated APOR observation. For the selected
request only, an explicitly marked March 2027 diagnostic can instead use the
sealed synthetic APOR carryforward. It is a demonstration assumption, not an
observed March rate.

The optional resale projection requires a single purchase allocation naming
the same collateral, four current seller/consumer date and price facts, and
the typed `valuations.record_hpml_prior_sale_review` source review. LOS
rechecks both linked written documents, the attestation, its fact and pricing
versions, and the original source dates before using them. The source review
is a staff attestation; it does not independently authenticate document
contents. Missing, changed or conflicting evidence holds the projection. The
prior-sale facts must have been recorded before consummation, including fact
order when timestamps tie.

This release has a resale-condition source row only for the agreement date
2026-10-07. The projection holds other dates, fractional-dollar prices and
ambiguous collateral rather than inferring a result. Whole-dollar amounts are
transmitted as exact integers; this is not permission to round cents. The
paired reviewer must still select the same released rule at the agreement date.
[12 CFR 1026.35(c)(4)](https://www.consumerfinance.gov/rules-policy/regulations/1026/2026-04-08/35/)
sets the resale conditions and written-source requirements.

A synthetic historical-source test uses an actual linked price review, a
scaffolded loan and recorded pricing: APR 9.000, APOR 7.370, a September 1
seller acquisition and an October 7 agreement. A $250,000 seller price and
$275,000 agreement are exactly a 10% increase; native HPML scope and spread
apply, and the second-appraisal rule does not apply. At $275,001 the native
second-appraisal result is unresolved because the required appraisal evidence
was not supplied. The scaffold does not claim a normal completed booking or a
negative fact about appraisal records.

`scripts/verify_rdd_d10.py` independently runs the normal HP-01 workflow,
including all existing closing gates and a typed synthetic prior-sale review.
The booked request uses its recorded APR and the marked March APOR assumption;
the pinned native reviewer finds HPML scope applies and HPML spread does not
apply. No second-appraisal result is asserted for that non-HPML transaction.
Set `RDD_REVIEW_ROOT`, `RDD_REVIEW_REVISION` and `RDD_REVIEW_PYTHON` to a clean
pinned reviewer with the same lock and run it through `scripts/dev.py run`.

County/unit geography remains held. The LOS can record a matching FHFA county
limit, but the sealed HPML wire lacks the `property_state_fips` and
`property_county_fips` fields that the current native county selector needs.
The rural-home classification is not proof of the separate rural-county
additional-appraisal exemption: the CFPB states its
[rural/underserved area tool is not applicable to that exemption](https://www.consumerfinance.gov/rural-or-underserved-tool/).
No county exception, full appraisal compliance or completion of a closing is
inferred from that absence. Existing closing gates remain unchanged.
