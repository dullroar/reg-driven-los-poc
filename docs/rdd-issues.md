# Joined demo issue reconciliation

Native source revision `fe6f9ac046387125566aeeffb1263ed48089741d` was inspected by exact
file or heading for all 63 assigned seeds. The baseline includes
open and deferred issues. The ledger preserves each seed's suite
disposition and records present native status separately. Native closure
does not establish suite-level behavior or a lender decision.

| Domain | Frozen open | Frozen deferred | Native open | Native deferred | Native closed |
| --- | ---: | ---: | ---: | ---: | ---: |
| atr | 0 | 4 | 0 | 4 | 0 |
| brr | 1 | 1 | 1 | 1 | 0 |
| cev | 1 | 0 | 1 | 0 | 0 |
| ecoa | 0 | 2 | 1 | 1 | 0 |
| elig | 1 | 0 | 1 | 0 | 0 |
| fcra | 0 | 3 | 0 | 3 | 0 |
| fzd | 1 | 2 | 1 | 2 | 0 |
| hmda | 1 | 2 | 1 | 2 | 0 |
| hpml | 0 | 1 | 0 | 1 | 0 |
| hvcre | 0 | 2 | 0 | 2 | 0 |
| llim | 1 | 2 | 1 | 2 | 0 |
| mla | 0 | 3 | 0 | 3 | 0 |
| respa | 0 | 4 | 0 | 4 | 0 |
| terr | 1 | 0 | 1 | 0 | 0 |
| trid | 0 | 2 | 0 | 2 | 0 |
| unresolved | 1 | 25 | 1 | 25 | 0 |
| ybs | 1 | 1 | 1 | 1 | 0 |

[CSV ledger](rdd-issues.csv) and [Foundation contract record](rdd-issues.json)
name each owner, the next verification and any retained local proof.

## Live accounting

The frozen open and deferred counts above remain unchanged. Live dispositions describe the bounded proof or policy and retain each native residual and next proof. Authority entries require counsel before production. A setting binding alone does not establish the whole issue.

| Domain | behavior_proved_residual | deferred_legal_boundary | excluded_boundary_verified | policy_bound_residual | policy_implemented | trace_partial_verified | wire_scope_limit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| atr | 0 | 0 | 0 | 3 | 1 | 0 | 0 |
| brr | 0 | 1 | 0 | 0 | 1 | 0 | 0 |
| cev | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| ecoa | 0 | 0 | 0 | 1 | 0 | 0 | 1 |
| elig | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| fcra | 0 | 0 | 0 | 2 | 1 | 0 | 0 |
| fzd | 0 | 0 | 0 | 2 | 1 | 0 | 0 |
| hmda | 0 | 0 | 0 | 3 | 0 | 0 | 0 |
| hpml | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| hvcre | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| llim | 0 | 0 | 0 | 3 | 0 | 0 | 0 |
| mla | 0 | 1 | 0 | 2 | 0 | 0 | 0 |
| respa | 1 | 3 | 0 | 0 | 0 | 0 | 0 |
| terr | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| trid | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| unresolved | 8 | 8 | 1 | 3 | 1 | 3 | 2 |
| ybs | 0 | 1 | 0 | 0 | 1 | 0 | 0 |

The partial trace entries prove only the named behaviors; their other followups remain open. LOS-059 retains external credit-report reconciliation even though the dated policy reader is bound. The source issue files preserve historical status and revisions.
