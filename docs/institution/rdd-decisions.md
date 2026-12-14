# Paired demonstration decisions

Recorded 2026-12-13. These are synthetic lender choices for the paired demo.
New defaults start 2027-03-03. Earlier acts retain their actual dated rules. D06
retains the supported 2024 YBS threshold window. D25 records the separate
2026-01-01 guidance-based adoption date. A choice does not prove an event or a
legal conclusion. Counsel must confirm material legal readings before real use.
The released `lender.*` records supply the atomic values and selectors; native
reader migration remains held until each owning step proves it. Fixtures below
are required future tests, not claims of executed tests.
The [decision record](../../plans/rdd-origination/reference/lender-decisions.md)
gives each choice and its source. The verified offline release stores its
dated rows in [the LOS projection](../../suite_data/projections/los.json).

| Decision | Control and workflow evidence | Fixture and expected result | Owner and missing-evidence fallback |
|---|---|---|---|
| D01 | Decision and dispatch dates; 15-day internal target, 30-day outer control; legal clocks separate | Day 5 decision, day 6 dispatch: policy escalation | 07; missing event date requires review |
| D02 | P-4 and written rate-review notice per borrower; legal recipient separate | TILA yes/no/unknown and oral notice; courtesy tracked separately | 07; unknown scope or delivery holds |
| D03 | Request, decision, written counteroffer, reasons and delivery retained separately | $425,000 requested, $400,000 approved with proof: explainable | 15; missing content or delivery requires review |
| D04 | Consent and withdrawal receipt/effect per person and document class | Queued electronic send one minute after withdrawal: policy failure | 15; uncertain event order requires review |
| D05 | Dated P-2, peer search, notice or concurrence and sequence | Same-day notice without sequence: no clearance | 12; missing roster or sign-off holds |
| D06 | P-5 normal-year assessment and unique income sources at origination | $349,999.99 qualifies; $350,000 does not | 08, 13; missing income or boundary-crossing experience requires review |
| D07 | Complete owner and voting inventory; active producer and beneficial ownership evidence | 9.99% versus 10%; exactly half votes; missing owner | 08, 13; trusts and ambiguous control require specialist review |
| D08 | Assigned independent evaluator issues linked version and reason; delivery rechecked | One-cent value change is material, not clerical | 07a; missing independence or version evidence holds |
| D09 | OI-02 blanket Y superseded for paired demo; independently reviewed exception evidence | Inherited Y alone cannot establish exemption | 09; missing dated support holds; historical scenarios remain |
| D10 | Comparable APOR, area and product limit at rate set; principal at consummation | $900,000 and 2.000 with missing applicable limit: unresolved | 06; stale or unsupported source requires review |
| D11 | Notice dates and recipient; ten-day internal target separate from legal reasonableness | Nine days before completion requires review | 09, 15; missing recipient or similar notice requires review |
| D12 | Fresh flood determination and separate building and pledged-contents allocation | Missing contents schedule does not prove no pledged contents | 09, 15; disputed private coverage goes to qualified review |
| D13 | Institution-year event from daily job; quarterly and annual reconciliation | Duplicate job creates one event; register remains draft | 07b; unknown reporter eligibility stays unknown |
| D14 | Primary responsibility at action date and independently approved correction | Locked register retains linked amendment proposal | 07c; competing claims stay unresolved |
| D15 | Request proceeds and aggregate credit denominators with dated judgment | Exactly 50% requires specialist review | 08, 12; missing allocation cannot establish eligibility |
| D16 | Dated portfolio extract, independent reconciliation and unique obligation IDs | $20m no warning; one cent over warns; $30m and one cent over differ | 08, 12; missing base or duplicate guarantee requires review |
| D17 | Verified obligations, cash flow and signed ability finding; DTI reconciliation tolerances only | Unmatched tradeline requires review; positive residual alone is insufficient | 09, 14; missing evidence cannot establish QM |
| D18 | Report use and score use separately; documented route and delivery per consumer | One of two consumers missing notice remains unresolved | 09, 15; unsupported route requires review |
| D19 | Creditor-open, precise and calendar days remain separate; retain original events | July 3, 2026 observed closure can count under the precise rule | 09, 14; missing closure or permitted reset evidence requires review |
| D20 | Same subject, request, version, event and measure; P-16 remains operational | Distinct receipt events are not a conflict; same-version spread conflict remains | 11, 17; missing identity is missing or different scope |
| D21 | OI-14 by record class, disposition and loan-life trigger; no purge | Missing trigger cannot authorize destruction | 10; unsupported period requires review |
| D22 | Separate existing stock and new purchases; allocate shared costs and reconcile cents | No new purchase does not prove no prior stock | 08, 12; missing holdings require review |
| D23 | Written inquiry context, channel, presence and refusal without narrative values | Video and absent co-applicant are distinct cases | 15; unknown permitted inquiry requires review; preserve MI-2 |
| D24 | Timely permitted source and covered-person scope; simulator label | Positive, negative, unknown and 36% boundary cases | 09, 16; stale evidence cannot establish safe harbor |
| D25 | 2025 rule boundary separate from 2026-01-01 demo adoption and dated LTV table | Test before, on and after both dates | 08, 13; missing table or disputed date requires review |

OI-10's historical blanket exclusions do not remove MLA or origination escrow
from this demonstration. Later servicing remains excluded. This guidance does
not amend the historical decision record. D09 supersedes the blanket OI-02 Y
assumption only for the paired demo; it does not rewrite historic facts.

The current set-aside list is OFAC screening, full SAFE Act registration and
ongoing compliance, RESPA servicing, SCRA and state law. Counsel must confirm
applicability. A recorded NMLSR identifier does not establish registration.
Revision 5 also records its earlier OI-10 answer and the later D-17 scope
change. Keep both records. The present demo includes bounded RESPA origination
and MLA work. It does not claim complete coverage of either regime.

P-16 remains a legacy operational summary. Its marks are `out_of_compliance`,
`attention`, `in_compliance` and `not_applicable`. The public revision 5 can
assign `out_of_compliance` when a gate milestone passes with a condition unmet.
The joined review must retain that operational mark and independently show the
known legal scope, deadline, evidence and legal outcome. Unknown coverage must
not become a regulatory failure merely because an operational hold exists.
The native 15-regime inventory and the suite's 18 domains count different
things. The separate auditor has no regulatory vote. D20 supplies the prospective
comparison policy. Counsel must confirm the legal status reading.
