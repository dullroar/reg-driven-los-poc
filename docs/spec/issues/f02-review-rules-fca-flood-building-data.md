---
id: f02-review-rules-fca-flood-building-data
spec_ids: [AR-16, OI-05, 160]
kind: gap
status: applied
---
## Resolution

Applied for the origination demo in `s09-flood` (revision 4). Each structure can record its own unit count and scoped Standard Flood Hazard Determination Form. AR-16 computes the minimum for the credit request across unique buildings and preserves the evidence per link. A repeat link does not add another building. Separate records can identify the same physical building explicitly. The rule does not infer identity from an address or value, and conflicting evidence needs review.

For an unambiguous single-building legacy record, collateral units and a collateral-level form remain valid input when a scoped value or form is not already recorded. The shortcut does not substitute for the building's insurable value and does not apply to several buildings on one collateral. N-06 keeps the current form IDs in its snapshot. This does not recertify historical receipts or establish an escrow exception. `a04-flood-escrow` projects policy-level findings onto the current form of each structure. A scalar form exception does not replace the retained policy-specific bases. Unsupported multi-property combinations remain open for review. See [the flood escrow issue](systest-s01-flood-escrow.md).

The detached-structure exemption requires evidence of the use of that structure. The presence of a dwelling or a consumer loan purpose cannot exempt a detached shed used for farm production. A detached personal-use garage that does not serve as a residence may qualify even when the primary residence does not secure the loan. A known nonbuilding row is not a separate flood determination or coverage unit. See [12 CFR 614.4932(c)](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S/section-614.4932) and [Interagency Flood Insurance Q&A, Exemptions Q1–Q3](https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm).

Revision 2 and the prior code follow-up in `g01-spec-revision-2-code-followups.md` described the earlier per-link implementation below.


## What the specification says

AR-16 needs the NFIP limit by property type. OI-05 uses a limit for each building and caps the sum at the loan balance.

## The problem

The structure records have no unit count or flood zone of their own. The rule runs per collateral link, but the cap is for the loan. The specification does not say how to allocate coverage across links.

## What this step did

The rule applies a separate limit and cap to each covered building on one collateral link. Non-residential structures use the non-residential limit. Residential structures use the unit count and flood determination of their collateral.

## Proposed change to the specification

Give each structure its own unit count and flood determination. Define how to allocate the loan-level cap among all covered structures, including those on different collateral links.
