# D10 Iowa two-unit predecision threshold

`scripts/verify_rdd_d10_iowa_threshold.py` runs three synthetic applications
through normal local intake, pricing, FHFA selection, appraisal reliance,
determination and G-03 operations. The property is in Story County, Iowa,
within the demo territory. The authenticated 2027 FHFA workbook object
`e51647a55f183588a8c6848daf6e25affb0b36f9d9695ebe9efad51573e5398c`
selects $1,095,250 for two units and $855,400 for one unit. Its source is the
[FHFA 2027 county workbook](https://www.fhfa.gov/document/d/cll/fullcountyloanlimitlist2027_hera-based_final_flat.xlsx),
archived in the installed release as `fhfa-county-2027`. The observed rate is
APR 9.280%, using the explicitly synthetic March APOR assumption of 7.280%.
This is a demonstration input, not a current legal APOR conclusion.

At the two-unit limit, AR-05 reports `hpml`; one cent above that limit it reports
`not_hpml` under the separate above-limit spread. A one-unit control at the
same principal also reports `not_hpml`. All three AR-12 determinations are
`in_territory`. At the two-unit equality point the real relied-on appraisal has
no interior-inspection evidence and G-03 reports `G03_INTERIOR_INSPECTION`;
its second-appraisal status is pending. No appraisal record or gate is changed
to obtain an approval.

These are **unbooked applications**, not the controlled Colorado staged
threshold case and not the optional 1.3 paired exchange. G-03 also reports
`G03_AR10_INELIGIBLE` for both two-unit rural-home applicants because the
current AR-10 rural-home path requires a single unit; it reports incomplete
ATR evidence, missing joint intent and application status in all three cases.
[12 CFR 613.3030(a)(2)](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-613/subpart-A/section-613.3030)
defines the rural home category as a single-family dwelling.
A producer or other eligibility route needs independently supported facts and
cannot be inferred from this fixture. The script does not create a decision,
loan, booked event, escrow account, second appraisal or compliance finding.

The protected HP-01 scenario explicitly expects APR 6.375%, a non-HPML result
and that same booked rate. A different high-rate booking cannot reuse that
scenario unchanged. A genuine booked high-balance HPML case therefore needs a
separate complete normal workflow and the missing eligibility, appraisal,
second-appraisal, escrow and closing evidence. This witness does not clear
those holds or change HP-01.

The county-limit operation now selects the verified D10 policy using
the recorded rate-set date. The March 3 adoption preserves use of the
rate-set year's published county table. An unsupported active policy
holds the operation. A rate recorded before the verified adoption date
retains its historical behavior. This check covers limit selection;
the actual consummation principal and completed closing evidence
remain distinct.
