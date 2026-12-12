---
id: k01-walk-findings-override-refusal
spec_ids: [DT-1]
kind: gap
status: applied
---
## What the specification says

An override of a determination takes effect only after a second user approves it.

## The problem

The specification gives no act that refuses an override. A request that nobody approves waits with no end.

## What this step did (the working assumption, the more restrictive reading)

The product has no act to refuse. A request that is not approved has no effect.

## Proposed change to the specification

Say whether a second user can refuse an override, and what the record of a refusal holds.

## Resolution

Owner decision of 2026-12-08, applied to the specification (revision 3). It is marked **[P: owner decision 2026-12-08; counsel to confirm]** in the specification. Option (b) chosen: a second user can refuse an override request. The record keeps the user, the time and the reason, and the request stays in the history. A refused request has no effect. Applied in section 3.9 ("Refusal of an override") and section 7.4 (new row). Code follow-up: `s01-spec-revision-3-code-followups`, item 13.

## Code follow-up

Step `s13-override` adds refusal to the existing determination review page and to the shared operation. A second user with the Approver or Compliance Specialist role records a reason. An examiner can read the request and refusal, including who acted and when. The first completed approval or refusal ends review of that request. Refusal leaves the underlying determination and any unresolved rule task unchanged. It does not displace an earlier approved override.
