---
id: 07q-continuity-guidance
status: done
depends_on: [07p-continuity-overlay]
touches:
  - docs/rdd-continuity-decisions.json
  - src/los/suite_data.py
  - tests/test_rdd_continuity.py
  - tests/test_rdd_setting_reader.py
lane: none
gate: python3 scripts/import_rdd.py --check && python3 scripts/project_rdd.py --check && python3 scripts/dev.py test tests/test_rdd_continuity.py tests/test_rdd_setting_reader.py tests/test_rdd_reader_deltas.py
requirements: [R1, R2]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-15T16:48:49Z"
evidence: gate passed 2026-12-15 (driver-verified)
---

# Complete the dated YBS, HVCRE and TRID inputs

Read [07p](07p-continuity-overlay.md), the [decision register](../reference/regulatory-decisions.md), and the pinned settings and sources. The reader audit on `17e07912` found three projected keys with no applicable March 2027 row. The 89-key law inventory did not include these two guidance keys and one interpretation key.

Extend the exact pinned values in `ybs.fca.small_income_guidance`, `hvcre.fca.implementation_guidance`, and `trid.presumed_receipt.after_mailing`. Use the pinned effective start and source provenance for each entry. Classify the guidance and interpretation in the catalog with their issuer, citation and scoped use. Preserve the separate HVCRE implementation date, YBS adoption, and actual TRID receipt evidence. Preserve the typed LOS admissions and the precedence of known Foundation rows. Update the local catalog digest. Keep the Foundation lock and files unchanged.

Require typed selection and provenance for each entry on March 1 and March 3, 2027. Check precedence on a date covered by each original row and no selection before its applicable window. Run the exact gate and record its result.
