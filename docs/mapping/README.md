# Native review mappings

These fragments describe the currently implemented fields, not completed regime
coverage. Each row names the LOS record or authenticated policy row, scope,
conversion, evidence and missing-data treatment. Semicolons in the source
column indicate multiple inputs needed for one derived field. Dates use the
institution time zone unless the field is a recorded date. Evidence carries
opaque source and version references, effective and recorded instants, and the
selected request reference; no underlying name, address, document body or
protected monitoring value is transmitted.

ECOA intake receipt and TRID sixth-item receipt are separate source events even
when their calendar dates coincide. An accepted counteroffer remains the
original ECOA action after the loan is later booked. A six-item TRID application
without consummation is `missing/pending_event`; the native schema requires a
consummation date. The March lending-limit base and APOR projection are the
explicitly documented synthetic release assumptions, not proof of a real
institution's capital or a public March APOR observation.

No mapper currently establishes native TERR, CEV, HVCRE, VMI, HMDA, FCRA,
ESIGN, RESPA or MLA cases. The corresponding cases remain held. A ready case
with a partial set of recorded facts does not establish applicability,
compliance, a negative fact, or a completed notice; the native evaluator owns
its conclusions. ATR, BRR, ECOA, ELIG, FZD, HPML, LLIM, TRID and YBS mappings
are deliberately narrow and omit facts they cannot prove.
