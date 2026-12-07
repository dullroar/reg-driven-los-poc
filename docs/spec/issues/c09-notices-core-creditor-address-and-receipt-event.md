---
id: c09-notices-core-creditor-address-and-receipt-event
spec_ids: [N-01, N-R3, DL-19]
kind: gap
status: applied
---
## What the specification says

N-01 must show the creditor name and address. N-01 has the event EV-11 "Notice of action delivered; applicant receipt". N-R3 requires E-SIGN consent for electronic delivery to a consumer.

## The problem

1. No parameter holds the address of the institution. The institution decisions give a name and the agency address only.
2. EV-11 has two meanings in one name: the delivery and the receipt. DL-19 needs the receipt time.
3. N-R3 says "consumer". The party record has no flag for a consumer. It has `party_kind`.

## What this step did (the working assumption, the more restrictive reading)

1. `notice_of_action_data` reads the parameter `institution_address`. If it is not set, the function stops with a `ControlError`. No notice goes out with a blank address. An operator must add the parameter (a file in `data/reference/parameters/`).
2. The send records EV-11 with no `received_at`. `record_receipt` records EV-11 again, at the time of receipt, with `received_at` and `receipt_basis` in the payload. It also records `notice_received:N-01` with the same payload. A reader of the receipt must use the EV-11 events that have `received_at`.
3. A party is a natural person unless `party_kind` is on file and is not `individual`. A natural person needs consent for electronic delivery.

## Proposed change to the specification

Add the institution address to the institution parameters. Split EV-11 into a send event and a receipt event, or say that two EV-11 events can exist. Define "consumer" for N-R3 in terms of a party attribute.

## Resolution

Applied. `institution_address` is in section 1.1. Section 6.2 says that two EV-11 events can exist (send and receipt) and that DL-19 reads the ones with `received_at`. N-R3 now defines a consumer as a natural person (`party_kind` is `individual` or not on file). The reference data still lacks the parameter: see `c20-spec-revision-1-institution-address-parameter`.
