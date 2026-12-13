---
id: e01-regime-status
spec_ids: ["DT-1", "G-03", "G-05", "DL-R1", "AR-09", "AR-16"]
kind: gap
status: applied
---
## What the specification says

Section 3.9 defines a determination and DT-1. Section 3.10 defines the statuses of a deadline. Section 7.3 defines the gates. Section 5 gives the outcomes of the rules. The specification defines no compliance mark and no regime.

## The problem

A compliance reader needs to see which applications are in and out of compliance in each regulation. The specification does not say how to make that summary.

## What this step did (the working assumption, the more restrictive reading)

The institution decided the marks (decision D-5 of plan role-pilot). A regime is a group of rules and deadlines of one regulation. The role-pilot catalog then had 13 regimes. The current `data/reference/regimes.csv` catalog has 15, including RESPA and MLA. The marks are:

| Mark | When |
| --- | --- |
| `out_of_compliance` | A legal deadline (class M) of the regime is `missed`. Or the application went past the milestone of a gate while a condition of the regime was not met. |
| `attention` | No mark above, and one of these: a rule has no determination; an outcome is `indeterminate`; an open legal deadline is due in `deadline_warning_lead_days` days or less; an override waits for approval. |
| `in_compliance` | The regime applies, and no mark above applies. |
| `not_applicable` | The outcome of each rule of the regime says that the regime does not apply. |

The worst mark wins, for a regime and for its subjects. An outcome after an approved override counts. `data/reference/regime_outcomes.csv` says for each outcome if the regime applies.

Readings that this step made:

1. **Milestones.** The step reads the current rows of each gate: G-03 after a decision to offer credit; G-04 after an adverse action notice; G-05 after consummation (with DL-30); G-06 after a released disbursement (only the contributed capital of AR-19); G-07 after booking. A condition that was met at the time and is not met now also gives red. G-01, G-02 and G-08 are not read.
2. **Indeterminate after consummation.** G-05 allows no `indeterminate` determination. Thus such an outcome gives red after consummation, not yellow.
3. **Gate conditions with no rule ID.** Joint intent and the checks of the reasons belong to Regulation B. The review rights text and the at-risk disclosure belong to borrower rights. The YBS flags belong to YBS. Other conditions (identity, lien position, terms, payee) belong to no regime and give no mark.
4. **No collateral.** An application with a credit request and no collateral has no subject for AR-13 and AR-16. These rules then say "does not apply". With no credit request, the mark is yellow.
5. **Waiting dates.** An open `not_before` row is the earliest date of an act. It does not give yellow.
6. **An open deadline in the past** that the daily command did not mark yet gives yellow, not red.
7. **Outcomes that say that a regime applies.** AR-14 `not_ybs`, AR-16 `exempt` and each outcome of AR-10, AR-11 (but `not_applicable`), AR-12 and AR-15 say that the regime applies.
8. **Regulators.** The specification names the Farm Credit Administration for the Regulation B notice. The step also gives it for the regimes of the FCA rules (12 CFR chapter VI). The specification names no regulator for `reg_z_trid`, `hpml`, `hmda` and `fcra`. Their regulator is `to verify`.

Limits that a reader must know:

- The regime `fca_borrower_rights` has one rule, AR-09. When AR-09 says `not_required`, the mark is "does not apply", although DL-18 to DL-23 and DL-25 can apply. A missed or near deadline of these still gives red or yellow.
- Some clocks have no completion event (section 7.2, "Clocks with no stop evidence"). The daily command marks such a row `missed`. The mark is then red although a person can have done the act.

## Proposed change to the specification

Add a section that defines the regimes and the four marks, as above. Name the regulator of each regime. Say whether `fca_borrower_rights` applies to each application, not only when AR-09 requires the disclosure.

## Resolution

Applied in revision 3, as a working answer of the institution (P-16). New section 7.5. The regulator of `reg_z_trid`, `hpml`, `hmda` and `fcra` stays "to verify".

Owner to decide: does `fca_borrower_rights` apply to each application? Options: (a) keep AR-09 as its one rule; (b) the regime applies when AR-09 requires the disclosure or a deadline of the regime has a row; (c) the regime always applies. Section 7.5 marks this open.

Owner decision of 2026-12-08: option (c), with the rows of part 617. The institution is an ACA, so `fca_borrower_rights` applies to each application. Each of DL-18 to DL-25 applies by its own trigger under part 617 in force, and AR-09 controls DL-24 alone. Section 7.5 says so. Code follow-up: item 19 of `s01-spec-revision-3-code-followups`.
