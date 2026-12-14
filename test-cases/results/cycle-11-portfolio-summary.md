# Local joined portfolio evidence

The linked cases use real local HTTP and deterministic reviewers. Both signed-in audiences agree on the decision commitments. The review leaves the synthetic databases unchanged.
Disabling the local helper returned a private unavailable state without changing the database.

- Foundation bundle: `656d8deccb9890f80864420ed8385ad3e949b64575066018edac330c0fe849c5`
- Shared lock SHA-256: `9cb23b7a47e86d4ea260634ff69b21ecdff5207c5ab7271e383309c3b189f020`
- Reviewer revision: `75f0ce3cc731b75a2ad58362a5bdfd22cc2bdbba`
- LOS witness input SHA-256: `e40b6ea4bf4b40d88affcd2bf45c8cf716eba6546619988fbb2917e854c740ca`
- Issue identities checked: 386
- Domains that returned native results: llim, brr, cev, trid, atr, hpml, ecoa, fcra, esign, respa, fzd
- Domains requiring additional fixtures: elig, terr, ybs, hvcre, vmi, hmda, mla
- Comparisons: booked_counteroffer trid different_scope, booked_counteroffer ecoa different_scope
- Native LOS and Compliance parity: booked_home hpml matched spread inputs and classification
- Auditor states: booked_home review_required, denial_before_notice review_required, denial_after_notice review_required, booked_counteroffer review_required

The released fixture inventory identifies D01–D25. The local run exercised these portions:

- D03 (partial) — separate requested, approved and booked amounts, notice and acceptance
- D20 (partial) — same-source HPML parity and distinct TRID and ECOA source events

Complete verification for all 25 lender decisions remains open.
