---
id: 07p-continuity-overlay
status: done
depends_on: [07o-repin-existing-binding, 03b-repin-review-wire, 08d-d16-warning-proof, 10a-retention, 10b-scorecard-projection, 20b-poc-prep]
touches:
  - src/los/rdd_continuity.py
  - src/los/suite_data.py
  - docs/rdd-continuity-decisions.json
  - scripts/check_rdd_coverage.py
  - tests/test_rdd_continuity.py
  - tests/test_rdd_setting_reader.py
  - tests/test_rdd_reader_deltas.py
lane: none
gate: python3 scripts/import_rdd.py --check && python3 scripts/project_rdd.py --check && python3 scripts/dev.py test tests/test_rdd_continuity.py tests/test_rdd_setting_reader.py tests/test_rdd_reader_deltas.py
requirements: [R1, R2]
agent: codex
claimed_by: reconcile no-worker
claimed_at: "2026-12-15T16:41:43Z"
evidence: gate passed 2026-12-15 (driver-verified)
---

# Implement the audited regulatory continuity overlay and verified reader-delta policy

## Inputs and boundaries

Read [regulatory-decisions.md](../reference/regulatory-decisions.md), [lender-decisions.md](../reference/lender-decisions.md), [alignment.md](../reference/alignment.md), and [contract.md](../reference/contract.md).

Do **NOT** modify `suite.lock.json` or anything under `suite_data/`. The pinned Foundation 1.1 release (`af2ac41293de11b5ca9efdbb37f753f1e1826935`) must remain cryptographically untouched so `scripts/import_rdd.py --check` and `scripts/project_rdd.py --check` stay green.

## Work

1. **Create `docs/rdd-continuity-decisions.json`:** Encode the exact synchronized continuity, 2027 federal adjustment, BLS CPI-W extrapolation, synthetic APOR benchmark, and institutional policy overlay specified in Sections 1–4 of [regulatory-decisions.md](../reference/regulatory-decisions.md). Every entry MUST carry:
   - `key`, `row_id`, `effective_start`, `effective_end`, `value`
   - `authority_class` (`regulatory_continuity`, `federal_published_2027`, `federal_published_2026_grace`, `cpi_extrapolation`, `extrapolated_benchmark`, `institutional_policy`, `regulatory_alignment_policy`, `audit_standard`, or `synthetic_demo_profile`)
   - `citation`, `source_url` (US Federal `.gov` URL or AICPA/PCAOB standard), `verified_snapshot_date`, `extrapolation_method`, `counsel_review_required_before_production: true`, and `rationale`
   - Include ALL 89 standing `law` keys (resolving 1-day 2026 snapshots and disjoint MLA dates to `ongoing`), 2027 published & extrapolated federal thresholds (`atr.qm.annual_amounts` `91 FR 80837`, `atr.qm.points_fees_tiers`, `atr.qm.rate_spread_tiers`, `atr.qm.small_creditor.asset_threshold` `$2,785,000,000` pre-April-1-2027 + `$2,885,000,000` CPI-W +3.6% extrapolated, `hpml.appraisal.small_loan_exemption` `$35,500`, `hpml.fhfa.national_one_unit` `$855,400`), cross-consumer keys (`respa.lender.annual_volume`, `mla.compliance_dates`, `hvcre.appendix_a.ltv_limits`), and all 31 resolved `unknown` rows (including `policy.native.chartered_territory`, `policy.native.lending_limit_base` `2026-01-01..2027-07-01`, `policy.native.flood_escrow_lender_profile` `$2.45B >= $1B`, `policy.native.hpml_small_creditor_escrow_exempt = false`, and demo identity settings).
2. **Create `src/los/rdd_continuity.py` and wire into `src/los/suite_data.py`:**
   - Integrate `load_continuity_overlay(root)` into the checked dated setting reader in `src/los/suite_data.py` so that:
     - Exact `known` rows in pinned Foundation `suite_data/projections/los.json` / `suite_data/config/lending.json` take precedence first (preserving 100% of historical 2025/2026 replay tests!).
     - When a setting has no Foundation row covering `as_of_date` (e.g., 1-day 2026 legal snapshot evaluated on `2027-03-01` or `2027-03-03`) or has `status == "unknown"`, `src/los/suite_data.py` resolves it from `docs/rdd-continuity-decisions.json` and attaches full overlay provenance metadata (`authority_class`, `citation`, `source_url`, `extrapolation_method`).
     - Explicit out-of-window negative test dates (e.g., `policy.native.lending_limit_base` on `2027-08-01`) remain unresolved as required.
3. **Update `scripts/check_rdd_coverage.py` per Section 5 of `regulatory-decisions.md`:**
   - Support `"status": "verified"` for reviewed local reader delta groups in `src/los/rdd_reader_deltas.json` (verifying exact AST multiset SHA-256, `source_step`, `reason`, and existing `focused_test`). `--strict` fails only when any group remains `"status": "held"`.
   - Support `"status": "verified_boundary"` in `docs/rdd-mapping.csv` for settings documented as out-of-scope or synthetic demo-profile constants (requiring non-empty `owner`, `reason`, and `test`), so `--strict` fails only on `"held"` rows.
4. **Write `tests/test_rdd_continuity.py` and update `tests/test_rdd_setting_reader.py` & `tests/test_rdd_reader_deltas.py`:**
   - Verify 2027-03-01 and 2027-03-03 resolution for standing federal `law` settings (`12 CFR 614.4353` LLIM, `12 CFR 614.4930` FZD, `12 CFR 1024` RESPA, `32 CFR 232` MLA, `12 CFR 1026.35` HPML, `12 CFR 1026.43` ATR/QM, `12 CFR 1002.9`/`1002.14` ECOA).
   - Verify historical 2025/2026 replay remains intact and out-of-window negative tests still hold.
   - Verify `check_rdd_coverage.py --strict` accepts `"status": "verified"` reader delta groups with matching SHA-256 and rejects `"held"` or mismatched-SHA groups.

## Acceptance

Run the exact gate. All tests pass, `suite.lock.json` and `suite_data/` are untouched, and policy steps `08a`–`09c` can read 2027 dated settings cleanly through `src/los/suite_data.py`.

## Resume notes

Ready for execution. Unblocks `08a-farm-policy` through `09c-product-policy`.

The local reader admits only the named source-only keys and two typed local inputs. It binds overlay reads to the exact release and catalog digest. The CPI-W values use the November-over-November BLS proxy, not the statutory annual-average calculation. The five MLA rows use the general 2016-10-03 compliance date; their pinned snapshot dates remain in provenance. The grace row cites the 2026 CFPB final rule. The unchanged gate and focused lint passed after these changes.
