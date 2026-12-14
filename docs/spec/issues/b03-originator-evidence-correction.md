---
id: b03-originator-evidence-correction
spec_ids: ["114", "AT-44", "AR-08", "G-08"]
kind: gap
status: deferred
---
## What the specification says

For a covered HMDA record, report the assigned NMLSR identifier of the person who actually originated the request. When more than one originator acted, use the person with primary responsibility on the action date under the institution's reasonable written policy. Use `NA` under the demonstrated general rule only if no identifier was assigned and none was required. [Regulation C commentary, paragraph 4(a)(34)](https://www.consumerfinance.gov/rules-policy/regulations/1003/interp-4/#4-a-34-Interp).

## The problem

The demo records stated sources and authorized staff assessments. It does not independently verify an external registry or model the full set of exceptions for purchased loans and partial exemptions. It also does not express the supersession of incorrect originator evidence on an open register. Competing primary assessments require review and do not produce an identifier.

## What this step did

B03 separated applicant assignment, a staff profile, and involvement on an exact request at the action date. The demo can show documented numeric identifiers and the supported `NA` route. A completed lock keeps its stored value and the IDs of its relied-on facts. No update claims outside verification or permission to submit.

## Proposed change

Define the reviewer, authority reference and correction act for superseding incorrect involvement without erasing originals. Keep separate handling for an open register and a locked register. Confirm the applicable policy, any purchased-loan rules and exemption eligibility before using them.

## Resolution

Deferred. Do not substitute a current staff assignment, guess an identifier or use an unproved exemption to clear a gap.

## Reviewed correction path

A compliance reviewer can supersede an action-date involvement when the prior and successor fact versions, request, source and reason are explicit. The reviewer must differ from the evidence authors. An open correction rebuilds only that request. The earlier completion evidence stays immutable. A locked correction is a separate pending proposal and retains the exact original row and lineage.

Competing primary claims still require review. A later assignment does not establish action-date responsibility. The records are staff attestations, not a registry check. Purchased-loan and unproved identifier exceptions remain unresolved. This path does not send a filing.
