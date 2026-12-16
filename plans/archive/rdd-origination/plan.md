---
gist: "Read me when: you plan or run rdd-origination for the Farm Credit RDD suite."
---

# Ask for an independent review from the loan file

Read the a6524b6 baseline, docs/spec, both memories, docs/institution, transfer records and cycle 10 before touching each area. Python 3.12, Decimal and scripts/dev.py apply. No new runtime dependencies or public gist push by a worker. Keep the revision 5 public record intact. Record new work in a local supplement and issue files. If the canonical text must change, prepare a reviewed amendment and use the existing operator-only sync procedure with separate publication authority. Do not fake a digest. Physical operations and reports stay behind the registry.

## Start here

Read [the lead handoff](reference/handoff.md), [goal](goal.md), [agreement](spec.md), [baseline assessment](reference/assessment.md), [technical decisions](reference/contract.md) and the relevant [regimes](reference/regimes.md). [The frozen inventory](reference/baseline.csv) gives baseline keys and hashes. It is a reconciliation seed, never runtime configuration. The [case inventory](reference/case-inputs.csv) lists native top-level inputs at baseline. Check nested, conditional and new fields directly in the pinned schemas.

Read [the catalog and issue rules](reference/alignment.md), [the 25 lender decisions](reference/lender-decisions.md), [the regulatory continuity and resolution register](reference/regulatory-decisions.md) and [the issue inventory](reference/issues.csv) before assigning work.

## Execution graph

| Step | Observable result | After | Owner |
|---|---|---|---|
| [01-import](steps/01-import.md) | Build an offline importer against the released contract | start | worker |
| [02-pin](steps/02-pin.md) | Install the operator-verified foundation export | 01-import | operator |
| [03-project](steps/03-project.md) | Make LOS reference data a checked projection | 02-pin | worker |
| [03a-repin-foundation](steps/03a-repin-foundation.md) | Bind the plan to the verified settings and source release | 03-project | operator |
| [03b-repin-review-wire](steps/03b-repin-review-wire.md) | Bind the plan to the verified 1.1 review release | 07o-repin-existing-binding | operator |
| [04-history](steps/04-history.md) | Preserve dual approval, provenance and replay | 03-project | worker |
| [05-interpret](steps/05-interpret.md) | Record the scoped LOS readings and tests to protect | 04-history | worker |
| [06-pricing](steps/06-pricing.md) | Repair HPML branching and its downstream obligations | 05-interpret | worker |
| [06a-baseline](steps/06a-baseline.md) | Validate the national pricing threshold against the matched release | 06-pricing | worker |
| [07-rights](steps/07-rights.md) | Separate lender reminders from evidenced legal obligations | 06a-baseline | worker |
| [07a-hpml-close](steps/07a-hpml-close.md) | Verify the evaluated HPML principal at closing | 07-rights | worker |
| [07a-revisions](steps/07a-revisions.md) | Let the assigned appraiser issue an evidenced revision | 07a-hpml-close | worker |
| [07b-year-end](steps/07b-year-end.md) | Produce the HMDA institution-year event through the daily job | 07a-revisions | worker |
| [07c-originator](steps/07c-originator.md) | Correct originator evidence without rewriting a locked register | 07b-year-end | worker |
| [07e-reader-deltas](steps/07e-reader-deltas.md) | Preserve explicit review holds for identified local reader changes | 07b-year-end | worker |
| [07d-setting-reader](steps/07d-setting-reader.md) | Read a dated setting from the matched LOS release | 07e-reader-deltas | worker |
| [07f-setting-binding](steps/07f-setting-binding.md) | Distinguish legacy sources from broken release bindings | 07d-setting-reader | worker |
| [07g-local-transport](steps/07g-local-transport.md) | Bound the local review subprocess and its pipes | 07f-setting-binding | worker |
| [07h-review-response](steps/07h-review-response.md) | Verify response identity and role at the LOS boundary | 07g-local-transport | worker |
| [07i-flood-order](steps/07i-flood-order.md) | Record actual fresh flood order and form evidence for one request and building | 07f-setting-binding | worker |
| [07j-policy-adoption](steps/07j-policy-adoption.md) | Verify pre-adoption policy dates without assuming missing rows | 07f-setting-binding | worker |
| [07k-escrow-evidence](steps/07k-escrow-evidence.md) | Record independent review of selected HPML escrow evidence | 07j-policy-adoption | worker |
| [07l-review-wire-v11](steps/07l-review-wire-v11.md) | Verify both review contract versions against the installed release | 03a-repin-foundation, 07h-review-response | worker |
| [07m-flood-reader-inventory](steps/07m-flood-reader-inventory.md) | Record the exact flood-duty reader changes under review | 07i-flood-order | worker |
| [07n-ybs-experience-evidence](steps/07n-ybs-experience-evidence.md) | Record a scoped farming experience range | 07j-policy-adoption | worker |
| [07o-repin-existing-binding](steps/07o-repin-existing-binding.md) | Replay the checked reader with an existing 1.1 binding | 07l-review-wire-v11 | worker |
| [07p-continuity-overlay](steps/07p-continuity-overlay.md) | Implement the audited regulatory continuity overlay and verified reader-delta policy | 07o-repin-existing-binding, 03b-repin-review-wire, 08d-d16-warning-proof, 10a-retention, 10b-scorecard-projection, 20b-poc-prep | worker |
| [07q-continuity-guidance](steps/07q-continuity-guidance.md) | Complete the dated YBS, HVCRE and TRID inputs | 07p-continuity-overlay | worker |
| [08a-farm-policy](steps/08a-farm-policy.md) | Read dated Farm Credit, eligibility and YBS choices | 07c-originator, 07f-setting-binding, 07q-continuity-guidance | worker |
| [08b-collateral-policy](steps/08b-collateral-policy.md) | Read dated valuation, flood and HVCRE choices | 07c-originator, 07i-flood-order, 07q-continuity-guidance | worker |
| [08c-d16-warning](steps/08c-d16-warning.md) | Project the dated internal lending-limit warning | 07f-setting-binding | worker |
| [08d-d16-warning-proof](steps/08d-d16-warning-proof.md) | Verify the warning for incomplete exposure | 08c-d16-warning | worker |
| [08-farm-values](steps/08-farm-values.md) | Finish the Farm Credit and valuation settings migration | 08a-farm-policy, 08b-collateral-policy, 08d-d16-warning-proof | worker |
| [09a-mortgage-policy](steps/09a-mortgage-policy.md) | Read dated HPML and repayment settings | 07c-originator, 07f-setting-binding, 07q-continuity-guidance | worker |
| [09b-notice-policy](steps/09b-notice-policy.md) | Read dated coverage and notice settings | 07c-originator, 07f-setting-binding, 07p-continuity-overlay | worker |
| [09c-product-policy](steps/09c-product-policy.md) | Read dated RESPA and military-credit settings | 07c-originator, 07j-policy-adoption, 07p-continuity-overlay | worker |
| [09d-protected-replay](steps/09d-protected-replay.md) | Restore dated policy handoffs in the original workflow and acceptance cases | 08-farm-values, 09a-mortgage-policy, 09b-notice-policy | worker |
| [09-consumer-values](steps/09-consumer-values.md) | Finish the consumer and disclosure settings migration | 09a-mortgage-policy, 09b-notice-policy, 09c-product-policy, 09d-protected-replay | worker |
| [10a-retention](steps/10a-retention.md) | Select retention policy at final committee disposition | 07j-policy-adoption | worker |
| [10b-scorecard-projection](steps/10b-scorecard-projection.md) | Project the dated fictional scorecard settings | 08d-d16-warning-proof | worker |
| [10c-farm-rule-readers](steps/10c-farm-rule-readers.md) | Bind remaining Farm Credit, eligibility, territory, YBS and lending-limit readers | 08-farm-values | worker |
| [10d-collateral-rule-readers](steps/10d-collateral-rule-readers.md) | Bind remaining valuation and flood rule readers | 08-farm-values, 10c-farm-rule-readers | worker |
| [10e-consumer-rule-readers](steps/10e-consumer-rule-readers.md) | Bind remaining ECOA, VMI, FCRA, HMDA, ATR and MLA rule readers | 09-consumer-values, 10d-collateral-rule-readers | worker |
| [10-controls](steps/10-controls.md) | Remove remaining lender defaults and enforce drift checks | 08-farm-values, 09-consumer-values, 07i-flood-order, 07k-escrow-evidence, 07l-review-wire-v11, 07m-flood-reader-inventory, 07n-ybs-experience-evidence, 10a-retention, 20b-poc-prep, 10b-scorecard-projection, 10c-farm-rule-readers, 10d-collateral-rule-readers, 10e-consumer-rule-readers | worker |
| [11-snapshot](steps/11-snapshot.md) | Build a minimized, dated snapshot of one credit request | 10-controls | worker |
| [12-map-farm](steps/12-map-farm.md) | Map ELIG, TERR, LLIM, BRR using native evidence | 11-snapshot | worker |
| [13-map-collateral](steps/13-map-collateral.md) | Map CEV, YBS, HVCRE, FZD using native evidence | 11-snapshot | worker |
| [14-map-mortgage](steps/14-map-mortgage.md) | Map HPML, ATR, TRID using native evidence | 11-snapshot | worker |
| [15-map-notices](steps/15-map-notices.md) | Map ECOA, FCRA, ESIGN, VMI using native evidence | 11-snapshot | worker |
| [16-map-other](steps/16-map-other.md) | Map HMDA, RESPA, MLA using native evidence | 11-snapshot | worker |
| [17-client](steps/17-client.md) | Call the actual review command safely | 12-map-farm, 13-map-collateral, 14-map-mortgage, 15-map-notices, 16-map-other, 03b-repin-review-wire | worker |
| [18-operation](steps/18-operation.md) | Expose the restricted read through operations and HTTP | 17-client | worker |
| [18a-directory](steps/18a-directory.md) | Expose the 18 independent domain results and legacy aliases | 18-operation | worker |
| [19-screen](steps/19-screen.md) | Give each audience one action on an existing screen | 18a-directory | worker |
| [20-tour](steps/20-tour.md) | Prove the cases through normal operations and the real reviewer | 19-screen | worker |
| [20a-issues](steps/20a-issues.md) | Reconcile all 63 LOS entries without erasing residual risk | 20-tour | worker |
| [21-joined-proof](steps/21-joined-proof.md) | Witness the paired demonstration at a frozen revision | 20a-issues | operator |
| [20b-poc-prep](steps/20b-poc-prep.md) | Verify LOS evidence and role access for the joined demonstration | 07n-ybs-experience-evidence, 07l-review-wire-v11 | worker |
| [21a-poc-proof](steps/21a-poc-proof.md) | Witness the scoped joined demonstration at pinned revisions | 20b-poc-prep | operator |
| [21b-poc-browser](steps/21b-poc-browser.md) | Reproduce the scoped officer and examiner browser views | 21a-poc-proof | operator |
| [21c-march-booked](steps/21c-march-booked.md) | Verify projected data in the synthetic March booked workflow | 21a-poc-proof, 21b-poc-browser | operator |
| [22-story](steps/22-story.md) | Create the executive overview and slide deck | 21-joined-proof | worker |
| [23-readers](steps/23-readers.md) | Separate WHY from setup and refresh agent context | 22-story | worker |
| [24-accept](steps/24-accept.md) | Run the LOS suite against the joined baseline | 23-readers | script |
| [25-release-review](steps/25-release-review.md) | Check all five business artifacts and the paired setup | 24-accept | operator |

## Scheduling and checks

Only the independent rows may overlap. Each step owns its output paths. Use directory grants narrowly for the relevant changes named in the step. Review all new paths before starting a worker. Shared tables, indexes and final artifacts have ordered writers. The lead can lower concurrency without changing dependencies. Use isolated scratch, databases and browsers. Run `python3 scripts/build_indexes.py` for changed plan, script or memory surfaces and `python3 scripts/check_context.py` after context changes. Generated reader artifacts belong to their named steps. Confirm the actual generator and derived diff before dispatch. New gates that refer to future files are deliverables of that step or a predecessor. Do not try to run them when installing these plans.

The step header supplies the editable files and exact Bash gate. The work and acceptance sections supply the callers, fixtures, expected result and protected behavior. Plan for roughly one to five minutes per focused gate after dependency setup, up to twice that under load. Allow the full timeout for a combined suite. These are scheduling estimates. Check the first timings and adjust concurrency before increasing cost. Use the driver's pause and amendment procedure if another path is required. Rebuild indexes, preflight and preview after each change. Run checks against the final merged revision, not old step worktrees.
