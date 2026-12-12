---
id: f01-review-rules-consumer-eir-shared-costs
spec_ids: [AR-09, '093']
kind: gap
status: applied
---
## Resolution

Applied (revision 2). AR-09 has a reading: the closing group, the shared costs and the per-loan shares must be recorded, and the shares sum to the original cost. The proof of concept does not record closing groups. The follow-up for code, with the test of two loans that close together and one that closes apart, is in `g01-spec-revision-2-code-followups.md`.


## What the specification says

AR-09 requires a documented method to allocate stock and charges among loans that close together. The OI-06 decision uses the loan principals as weights for shared costs.

## The problem

Section 3.7 puts each fee and stock purchase on one credit request. It does not identify a shared cost or the requests that share it. Requests on one application do not necessarily close together. The AR-09 allocation method alone cannot tell the pricing service which amounts to share.

## What this step did

The calculation still reads the amounts recorded on each request. Do not infer a shared cost from an application ID or from equal charge amounts. The allocation helper now splits small amounts without a negative share.

## Proposed change to the specification

Define how to record the closing group, the costs shared by the group, and the source of the per-loan allocation. Require the per-loan shares to sum to the original cost. Require a test with two loans that close together and a third request that closes separately.

## A13 implementation boundary

A planned group explicitly records its borrower, same-application credit requests, planned closing evidence, applicable allocation-policy version, source costs, eligible stock members, principal fact versions and exact shares. Replacing a group creates an immutable revision with the same borrower and members. The recorded group supports pre-closing disclosure; it is not proof that the loans actually closed together.

The current document entity has no application or credit-request parent, and the current EV-16 is application-wide. Neither establishes that a particular document proves co-closing of the selected requests. The service therefore refuses an actual-closing assertion. Cross-application grouping for a common borrower also remains outside this implementation; sharing an application alone never creates a group.

Each loan keeps its own charges and reads only its share of shared costs. The two pricing and disclosure paths use the same current assessment. A changed principal or policy makes the recorded group need review until a new revision uses the current evidence. Earlier pricing facts, disclosures and group revisions remain in the history. The closing check uses written disclosure for each applicable request and does not count another request's disclosure as proof.

The calculation also corrects the direction of the stock retirement cash flow. If the demo assumes stock is retired at the end, the borrower receives that amount. It reduces the net final payment. The demo's timing assumption does not promise retirement. The board has discretion, and the notice still states that stock is at risk. [12 CFR §§ 617.7125 and 617.7130](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/pdf/CFR-2025-title12-vol7-part617.pdf#page=6).
