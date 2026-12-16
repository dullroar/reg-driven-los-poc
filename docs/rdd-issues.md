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

## Live accounting checkpoint

The live columns preserve the frozen statuses. They link each seed to its
native issue and, where available, the mapped setting reader and test. The
live disposition `evidence_review_required` does not claim closure. The
residual and next proof retain the native issue's problem and proposed change.
All 63 entries need individual proof review before a live resolution can be
claimed. In particular, LOS-059 retains external credit report reconciliation.
The frozen domain totals above are unchanged. Counsel review remains required
for the authority entries before production.
