---
id: o01-gist
status: pending
depends_on: [s01-spec]
touches:
  - docs/spec/gist-sync.json
lane: none
agent: operator
gate: python3 scripts/spec_sync.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Publish the approved specification revision

## Change

The repository gives the operator ownership of the public gist. Follow its normal sync process after review of the source corrections. Do not replace the sync record by hand.

## Done when

The checked copy and the approved revision agree. Record the command and result here.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
