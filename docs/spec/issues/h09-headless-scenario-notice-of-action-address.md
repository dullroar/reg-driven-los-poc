---
id: h09-headless-scenario-notice-of-action-address
spec_ids: ["N-01", "IC-7", "1"]
kind: improvement
status: applied
---
## What the specification says

The notice of action (N-01) names the creditor and its address. A change of a parameter needs a proposer and a second administrator who approves it (IC-7).

## The problem

The reference data has no value for the parameter `institution_address`. The notice reads it. So `decisions.send_notice` refuses with a `control` error on a clean database.

The API can not set the parameter alone. The demonstration users have one administrator. The proposer and the approver must be two different users. So a headless client can not send N-01 for an approved loan. The path to booking does not need N-01 for an approval, so the loan still reaches `booked`.

## What this step did (the working assumption, the more restrictive reading)

The scenario test sends N-01 and accepts either success or the `control` refusal. It does not change the parameter. The step can not change the reference data.

## Proposed change to the specification

List the parameters that a notice needs (the address of the institution first) in the list of reference data. Say whether an approval needs N-01 before the applicant accepts the commitment. Give the demonstration data a second administrator.

## Resolution

Applied by step `s03-notice-address-and-admin` of plan `systest-fix-1`. The specification already names `institution_address` (section 1.1, revision 1) and says that N-01 is not produced without it.

- The reference data has an invented address (`data/reference/parameters/systest-s03-notice-address.csv`).
- The demonstration data has a second administrator, `u-admin2`.
- The scenario test now needs a successful N-01.

The sections above describe the state before this step. One question stays for counsel, and this step does not answer it: must N-01 precede the acceptance of the commitment?
