# Local RDD acceptance

The synthetic loan origination and independent Compliance review passed the local acceptance checks on 2026-12-16.

| Input | Verified revision or digest |
| --- | --- |
| Integrated LOS | `852899d6d147a9405d4fdf509dba74f1da656386` |
| Completed Compliance | `d2acf62e278770b4838cbf4b6a55901f3522ad56` |
| Foundation | `af2ac41293de11b5ca9efdbb37f753f1e1826935` |
| Shared lock SHA-256 | `9cb23b7a47e86d4ea260634ff69b21ecdff5207c5ab7271e383309c3b189f020` |

## Evidence

The driver ran the full LOS suite and the HTTP workflow from clean revision `4afc842fcd90f4a3f353cf7c9321f9e8bbdcd540`.

- LOS strict coverage reported zero held setting rows and zero held reader groups. Compliance strict coverage reported zero unbound settings, zero duty holds and zero open supported-reader cohorts.
- The [joined record](../test-cases/results/cycle-11-summary.md) and [domain matrix](../test-cases/results/cycle-11-matrix.csv) cover 18 native domains, 25 live decision witnesses and 386 issue identities. The two review roles shared the same evidence commitments. The record lists each decision's scope and residual hold.
- The LOS release gate passed all 18 commands. The full regression passed 26 catalog tests and 6,235 other tests. It recorded 20 skips and 23 passing subtests. The HTTP suite passed all 70 cases with 3,499 API calls.
- The full offline suite skipped 13 optional Foundation 1.3 HPML checks and one optional Foundation 1.2 VMI check. It also skipped one D14 test, four D16 cases and one local role-and-scope test that require a paired reviewer. The joined replay ran the D14 and D16 witnesses with zero skips. The separate pinned local role-and-scope test passed.
- A fresh LOS standalone launch reached the role chooser and retained the local directory when independent review was unavailable. The paired launch used the same release and returned a native review. The Compliance standalone smoke passed two checks. The booked Chromium walk exercised five roles and denied the independent review to the three restricted roles.
- The directory checks verified the three READMEs, the executive overview and the deck. All 12 PowerPoint renders were inspected. The overview and briefing cite the joined record.

## Source access and release limits

The authority-link check used the canonical directory. The automated reader opened the consumer-law links and the FCA YBS guidance. Some direct eCFR links for the FCA domains required an alternate reader. The [2025 annual CFR](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7-chapVI.html) supplied the dated FCA locators for the checks. The pinned auditor source was available in the matching local history as a separate institution policy.

The executive overview and briefing paths linked from Compliance resolve in the local LOS checkout. External publication links are pending. The evidence is for synthetic origination and independent review. Real borrowers, production identity, external filing, servicing and enterprise reconciliation remain outside this run.

`counsel_review_required_before_production: true`
