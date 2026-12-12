---
id: o01-gist
status: done
depends_on: [z01-spec-revision]
touches:
  - docs/spec/gist-sync.json
lane: none
gate: python3 scripts/spec_sync.py check
agent: operator
claimed_by: operator
claimed_at: "2026-12-12T12:50:25Z"
evidence: gate passed 2026-12-12 (operator step, driver-verified)
---

# Publish the approved specification revision

## Read first

- The record of step `z01-spec-revision`: the list of issues that the owner must decide.

## Change

The repository gives the operator ownership of the public gist. Follow its normal sync process after review of revision 4. Do not replace the sync record by hand.

## Added by the owner decisions of 2026-12-09

- This step runs once, after the last specification step (`z01-spec-revision`). The specification changes in several steps of this plan, and the gist must be equal to the last one.
- The operator gives the owner the list of deferred issues before the copy. Then the operator runs `python3 scripts/spec_sync.py push`.

## Done when

The checked copy and the approved revision agree. Record the command and result here.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

- On December 12, 2026, the owner approved publication of revision 4. `python3 scripts/spec_sync.py push` published gist version `bcac8abe2d5c`. `python3 scripts/spec_sync.py status` confirmed that the public file equals the reviewed file. `python3 scripts/spec_sync.py check` passed against the generated sync record.

## Resume notes

- Revision 4 passed the full gate in `z01-spec-revision` and merged at `06ab4f6`. The specification SHA-256 is `299ac65d5e2451a595d3897407afeffd3d38d6be20fc9b766d8d192f7a2638eb`.
- The [owner and counsel record](../records/owner-to-decide.md) lists 42 deferred items.
