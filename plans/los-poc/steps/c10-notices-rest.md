---
id: c10-notices-rest
status: done
depends_on: [c09-notices-core, c01-calc]
touches:
  - src/los/notices/content.py
  - src/los/notices/templates/N-04.txt.j2
  - src/los/notices/templates/N-05.txt.j2
  - src/los/notices/templates/N-06.txt.j2
  - src/los/notices/templates/N-07.txt.j2
  - src/los/notices/templates/N-08-LE.txt.j2
  - src/los/notices/templates/N-08-CD.txt.j2
  - src/los/notices/templates/N-09.txt.j2
  - src/los/notices/templates/N-10.txt.j2
  - src/los/notices/templates/N-11.txt.j2
  - data/reference/notices.csv
  - tests/notices/test_n04_n11.py
  - docs/spec/issues/c10-notices-rest-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require N-04 N-05 N-06 N-07 N-08 N-09 N-10 N-11
claimed_by: claude sonnet
claimed_at: "2026-12-04T18:09:57Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Add the notices N-04 to N-11

The other notices of specification section 8. Each one is a template, a data function and a test for each required content item.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 8 (N-04 to N-11), rule AR-09, section 3.7.
- `docs/institution/decisions.md`.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Add the rows to `data/reference/notices.csv`. `event_on_send`: N-08 Loan Estimate gives `EV-05`; the Closing Disclosure gives `notice_sent:N-08-CD` and its receipt gives `EV-14`; the others give `notice_sent:<ID>`. `event_on_receipt` for N-06 is `notice_received:N-06` (the record of borrower receipt is required).
- `src/los/notices/content.py`: one data function for each notice, `<id>_data(rt, application_id, credit_request_id=None) -> dict`, that reads facts, determinations and parameters. Mark each with `@implements("N-04")` and so on.
- N-04 (FCA initial disclosure): the interest rate; the effective interest rate (from the `eir` fact); the amount of stock or participation certificates required and included in the rate; all origination charges included; the statement that the stock is at risk and can be retired only at the discretion of the board; the loan options with terms and borrower rights; for an adjustable rate: when and how much the rate can change, how often, the limits, the factors, and for an external index how to get index information and when written notice of changes comes. The template holds nothing else (it must not be combined with unrelated information): a test proves that the rendered text has no other section.
- N-05: the right to request a review of the rate; the lender reviews, explains the basis in writing and explains how the credit status can improve. N-06: the SFHA warning, the purchase requirements, NFIP and private coverage, the encouragement to compare policies, and if federal disaster relief can be available. N-07: a clause that follows the model clause of 12 CFR Part 614 Subpart S Appendix A in substance; write an issue that a person must compare it with the appendix. N-09: the committee decision and its reasons. N-10: the monitoring information statement (requested by the federal government to monitor compliance; voluntary; the lender must note ethnicity, race and sex by observation or surname when the applicant does not furnish it in person). N-11: borrower, operations location, credit type.
- N-08: the Loan Estimate and the Closing Disclosure are large regulated forms and the specification marks their content **[U]**. Write two plain summary sheets that print the terms, the fees with their tolerance buckets and the dates, each with a first line that says: `Summary for the demonstration. This is not the regulatory form.` Write an issue of kind `gap` that names the deferred content.
- Tests with `pytest.mark.spec(...)`: one assertion for each content item of each notice; N-04 for a fixed and for an adjustable rate.

## Do not change

- The rows of N-01 to N-03 in `notices.csv`, and the files of step c09.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c09-notices-core: `render`, `send_notice`, `notices.csv`.
- c01-calc: the EIR calculation.

## Done when

- Each required content item of N-04 to N-11 has an assertion, or an issue says why not.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require N-04 N-05 N-06 N-07 N-08 N-09 N-10 N-11`. Result: 1094 tests passed; 8 IDs have markers. Date: 2026-12-04.

Interfaces for later steps:

- `los.notices.content`: `n04_data`, `n05_data`, `n06_data`, `n07_data`, `n08_le_data`, `n08_cd_data`, `n09_data`, `n10_data`, `n11_data`, each `(rt, application_id, credit_request_id=None) -> dict`. With no credit request named, the application must have exactly one.
- Notice IDs in `notices.csv`: `N-04`, `N-05`, `N-06`, `N-07`, `N-08-LE`, `N-08-CD`, `N-09`, `N-10`, `N-11`. Send events: `N-08-LE` gives `EV-05`; the others give `notice_sent:<ID>`. Receipt events: `N-08-CD` gives `EV-14`; the others give `notice_received:<ID>` (N-06 included).
- N-06 and N-07 read the first collateral of the credit request whose flood determination has `in_sfha = Y`. N-07 needs `escrow_required = true`; N-05 needs the parameter `offers_differential_rates` to be true. Else `ControlError`.
- The N-08 sheets start with the line `Summary for the demonstration. This is not the regulatory form.`
- Issues: `c10-notices-rest-n08-content-deferred`, `c10-notices-rest-n07-model-clause-compare`, `c10-notices-rest-n04-n06-readings`.

## Resume notes

(none)
