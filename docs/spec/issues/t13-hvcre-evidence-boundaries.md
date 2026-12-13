---
id: t13-hvcre-evidence-boundaries
spec_ids: [AR-19, "140", "143"]
kind: gap
status: deferred
---

## What the specification says

AR-19 classifies an exposure under 12 CFR 628.2. Appendix A supplies category-specific loan-to-value limits. The FCA described a later permitted implementation date in its [October 2024 memorandum](https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/303/ImplementationDateHVCREFinalRuleInfoMemo.pdf).

## The problem

The current origination-date input is a proposed closing date, not a reliable historical consummation date or a recorded material underwriting change. The regulatory exclusion refers to loans made before 2025-01-01; FCA permitted implementation until 2026-01-01. The `hvcre_start_date` parameter contains the former date but only has a version effective from 2026-01-01. A unit test that supplies this value in a mock context for a 2025 date does not exercise the live effective table. Do not treat this test as establishing historical behavior. Existing historical treatment is retained pending an actual exposure-date and material-change model.

The supported capital route requires a same-application document event recorded before the attestation and uses a documented single-property category and total lien attestation and a linked relied-on as-completed appraisal. It does not independently validate the contents of the supporting document, the borrower's appraiser's qualifications, ownership or encumbrance of contributed capital, or the appraisal's connection with the extension. Evaluation in place of an appraisal, multiple properties, pooled security, 1–4-family owner-occupied insurance or government-guarantee relief, and other exceptions are not modeled. A bare LTV flag cannot establish the exclusion. The table values are regulatory reference data from the [2026 technical correction](https://www.govinfo.gov/content/pkg/FR-2026-01-26/html/2026-01368.htm), not an institutional policy. G-06 holds saved version 1 capital and agricultural exclusions pending re-evaluation; other saved outcomes and historical booked snapshots remain unchanged.

The agricultural evidence is a documented staff attestation of bona fide farmer status and agricultural or aquatic needs; agricultural land is a separate collateral fact. The current LOS also uses AR-01 and excludes farm construction and land development independently. Aquatic real estate and evidence binding the identified farmer and operation need further modeling. The [2024 final rule](https://www.govinfo.gov/content/pkg/FR-2024-04-10/html/2024-07060.htm) discusses material changes and farm property construction.

A verified EV-20 with a failed or contradictory condition retains an operative indeterminate hold and identifies the prior HVCRE determination. It does not itself prove a legal violation or the risk weight actually booked. Capital reporting and determination of noncompliance are outside this LOS control.

## What this step did

The rule preserves a hold where the recorded capital or agricultural evidence is insufficient and records the failed reclassification conditions.

## Proposed change

Model actual closing and subsequent material changes, substantiate appraisal and lien scope, implement permitted evaluations and the other Appendix A cases when supported by institution evidence, and bind the agricultural attestation to the borrower and operation. Decide historical treatment with the institution and counsel. Add a separate examiner finding only when the assigned classification and risk weight can be established.

## Resolution

Deferred. Keep unsupported paths in review; preserve separate proven exclusions and current historical records until the evidence model is established.
