---
id: 08a-farm-policy
status: blocked
depends_on: [07c-originator, 07f-setting-binding]
touches:
  - src/los/rules/ar10_eligibility_class.py
  - src/los/rules/ar11_scope_of_financing.py
  - src/los/rules/ar12_territory.py
  - src/los/rules/ar14_ybs.py
  - src/los/rules/ar15_lending_limit.py
  - src/los/services/relationships.py
  - src/los/services/guarantees.py
  - src/los/reports/ybs.py
  - src/los/risk_rating.py
  - tests/rules/test_farm_policy_rdd.py
  - docs/rdd-farm-policy.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_farm_policy_rdd.py tests/rules/test_ar10.py tests/rules/test_ar11.py tests/rules/test_ar12.py tests/rules/test_ar14.py tests/rules/test_ar15.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Read dated Farm Credit, eligibility and YBS choices

Read the local agent contract, the original [08-farm-values step](08-farm-values.md)
and its linked decisions, baseline inventory, reader census and regime
examples. Apply its original Work and Acceptance for the paths assigned
here. It retains the original combined gate and evidence consolidation.

Own ELIG, TERR, LLIM and YBS settings and the narrow supported D05–D07 and D15–D16 native reader behavior. Use dated portfolio and income evidence and preserve historical classifications and the distinction between legal and lender routes.

Reproduce the protected cases and reach each new check through the
normal rule or service. Use the checked reader, demonstrate real dated
selection and a changed-value effect, and retain source and applicability
holds. Record affected setting key, selected row, native reader and test,
with the unresolved scope, in `docs/rdd-farm-policy.csv`. Have the lead review any
additional writer or current release gap. Do not change protected
assertions or approve a missing setting.

## Resume notes

The clean worker checkpoint is `94848d4` on
`step/rdd-origination/08a-farm-policy`. The local dated rule
checks and mutation evidence are retained in the scoped reader
fragment, along with the protected historical behavior.

The approved charter and farm-credit authorities have narrow
2026 source windows. There is no matching 2027 legal lending-limit
row for the March base. Existing model and shared gates do not
prove D05 no-peer search, D15 separate aggregate and second review,
signed normal-year or complete entity ownership, and independent
portfolio evidence. Candidate observations stay separate from final
eligibility and booked flags.

Resume when the applicable source and catalogued evidence are
available. Preserve the original family acceptance and exact gate.
