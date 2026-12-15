---
id: 07k-escrow-evidence
status: done
depends_on: [07j-policy-adoption]
touches:
  - data/reference/attributes.d/rdd-pricing.csv
  - src/los/services/facts.py
  - tests/api/test_rdd_escrow_evidence.py
  - docs/data-dictionary.md
gate: python3 scripts/dev.py test tests/api/test_rdd_escrow_evidence.py tests/api/test_hpml_pending_appraisal.py tests/api/test_operation_roles.py && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_api_parity.py --docs
lane: none
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T03:26:01Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Record independent review of selected HPML escrow evidence

Extract the independent D09 evidence act. The current native appraisal
and prior-sale evidence paths do not record the selected small-creditor
escrow exception assessment or independent review. Leave its legal
effect to the later applicable source and pricing verification.

Reuse the authorized request fact and source document entry paths.
Store a typed scoped assessment and a distinct approval referencing
the exact assessment fact version. Validate the application and
request, actual linked evidence document, source/date/vintage and
review chronology at the write boundary. Validate authorized reviewer
identity server-side, with independence from the assessment author.
Changing the assessment leaves earlier approval history intact and
unusable for the new selection. Do not treat OI-02, an ATR/QM
decision, or a generic status as this evidence.

Prove two actual authorized actors on the ordinary HTTP path,
with positive observed evidence through the verified policy window
and missing, wrong request, stale version, same actor and replay
cases. Preserve original evidence and role guards. The recorded
approval is a policy evidence act and must not grant an exception,
change underwriting or bypass a closing gate.

## Resume notes

The two typed records use the approved `rdd-pricing.csv` supplement and the existing fact and document operations. They bind the actual author, independent compliance reviewer, planned event fact, source metadata versions and active D09 policy rows. These are attested evidence records and do not establish a legal exemption. The native document link is application-level; the request scope is an attestation, not independently proven document content.

The host diagnostic passed six HTTP cases. A seventh case was added to prevent backdating before source metadata was recorded. The lead must run the exact combined host gate on the committed head.
