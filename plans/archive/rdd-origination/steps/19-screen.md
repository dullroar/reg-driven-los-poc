---
id: 19-screen
status: done
depends_on: [18a-directory]
touches:
  - src/los/web/routes/applications.py
  - src/los/web/routes/compliance_file.py
  - src/los/web/templates/applications/show.html
  - src/los/web/templates/compliance_file/show.html
  - src/los/web/templates/compliance_file/independent_review.html
  - src/los/web/static/**
  - tests/web/test_rdd_review.py
  - tests/browser/rdd_review_check.py
  - src/los/web/routes/compliance.py
  - src/los/web/templates/compliance/**
  - src/los/web/templates/dashboard/**
lane: none
gate: python3 scripts/dev.py test tests/web/test_rdd_review.py tests/web/test_applications.py tests/web/test_compliance.py && python3 scripts/check_api_parity.py --docs
requirements: [R3]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T13:56:20Z"
evidence: gate passed 2026-12-16 at tree ba06b9099a91 (driver-verified)
---

# Give each audience one action on an existing screen

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Place a per-request action on the officer application and the examiner file. Show results in one compact accessible disclosure. Use operate only. Show the current request, as-of, summary, one next action or main finding and expandable evidence. Keep all overflow accessible. Distinguish lender policy and review limits, native and reviewer statuses. Show keyboard focus, progress, timeout, rerun, changed file and offline states. Escape all text. Keep existing headings, links and other desks intact. No global dashboard or extra role. Use the same 18-domain list for the existing compliance view and the two role disclosures. Group compactly by work area. Default to actionable items. Make every domain reachable with one expansion. Show the auditor separately. Offline states preserve local results with an explicit unavailable review. No second dashboard.

## Acceptance

Exercise both views and every hidden role. Test keyboard-only use, screen-reader labels, readable contrast, narrow window, safe links and print. No examiner-only markup in the officer DOM or response. A browser walk must use a real review at the join. Compare all headings and links, collapsed and expanded, with the canonical directory. Cover an empty review and mixed results.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The authorized independent review page shows all 18 canonical domain names
and primary links, plus the separate auditor policy. Local evidence and
reviewer results retain separate labels. The route tests check both roles
and absence of examiner details in the officer response. The booked
Chromium witness exercises the two viewing roles and three restricted roles.
The original screen gate still owns the remaining accessibility and
complete-case checks.

### Resolution directives · 2026-12-16

After `18a-directory` is `done`, verify the officer and examiner disclosures, 18-domain + separate auditor headings/links, hidden-role refusals, offline fallback, empty/mixed results, and keyboard/ARIA/escaping checks within `touches` (reusing the booked five-role Chromium witness from `21c-march-booked.md`). Run the unchanged header gate and mark `19-screen` `done`.

## Closure evidence

The unchanged screen gate passed 25 tests and API parity reported zero problems. Five additional independent-review tests passed. The local directory remains available when the independent review is unavailable or stale. The real booked Chromium witness passed for both review roles and denied three other roles. At 375 pixels the pages did not overflow. Keyboard activation opened all 18 links. Chromium print media with print events showed the domain list and restored the collapsed state afterward.
