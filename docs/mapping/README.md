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

TERR, HVCRE, VMI, HMDA and MLA remain held. The remaining mappings
establish only the recorded fields listed in the fragments. A ready case
can still have open applicability, compliance and notice questions.
The native evaluator owns those conclusions.
