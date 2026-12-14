# D14 action-date originator evidence

LOS records each request's originator involvement through the typed
`originators.record_involvement` operation. The action-date FIG-95 selector
requires documented involvement and a valid identifier or an explicitly
supported not-applicable basis; it does not infer the originator from assignment
or a profile. These records are staff attestations, not external registry
verification.

The synthetic witness in `tests/api/test_d14_action_originator.py` exercises
actual involvement, build, quarter lock and correction operations:

- In an open quarter, an independent compliance user's source-version-bound
  correction applies, rebuilds the selected register row and preserves the
  original row and lineage digests.
- In a locked quarter, the correction stays `pending_locked`; the existing row
  and lineage bytes remain unchanged. The competing current involvement
  records do not silently select a replacement for the locked row.
- A wrong action date remains unresolved. Examiner is read-only and retries of
  the same correction return the same result.

Before creating a new locked-quarter proposal, the operation selects the
authenticated `lender.d14.locked_amendment` row `d14-locked-amendment` on the
correction act date. Its supported value preserves the locked original and
records a linked proposal. A verified pre-adoption act keeps the historical
path; an unavailable or changed active policy holds a new proposal. Exact
retries return the previously recorded proposal without rewriting it, and open
quarter corrections do not use this locked-only setting. This does not prove
external registry verification, filing or regulator acceptance. The other D14
settings and the protected reader-delta groups remain separate.

The suite exchange contract prohibits the `lar` object. The native HMDA
originator identifier check reads `/lar/nmls_identifier`; the existing wire
therefore cannot carry that item, even when the LOS register and its lineage
establish a value. A test confirms that the clean pinned reviewer rejects a
synthetic `lar` object. No register, personal identifier, or invented fact is
inserted into the review payload. A positive paired native D14 identifier
finding requires a separately reviewed contract and privacy design; this local
witness does not supply it.

To run the reviewer guard, set `RDD_D14_REVIEWER`,
`RDD_D14_REVIEWER_REVISION`, and `RDD_D14_REVIEWER_PYTHON` to a clean pinned
reviewer and interpreter with the identical suite lock, then run
`python3 scripts/dev.py test tests/api/test_d14_action_originator.py -q`.
Without those values the reviewer guard skips while the LOS witnesses run.
