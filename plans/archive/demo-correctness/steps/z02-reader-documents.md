---
id: z02-reader-documents
status: done
depends_on: [z01-spec-revision]
touches:
  - README.md
  - docs/README.md
  - docs/what-this-proves.md
  - docs/extending.md
  - docs/demo-script.md
  - docs/regulatory-reporting.md
  - docs/architecture.md
  - docs/run-with-docker.md
  - docs/traceability.md
  - docs/walkthrough
  - docs/job-aids
  - plans/archive/demo-correctness/records
  - tests/tools/test_check_docs.py
lane: none
gate: python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T10:57:08Z"
evidence: gate passed 2026-12-12 (driver-verified)
---

# Make the reader documents say what the product does now

## Read first

- `docs/what-this-proves.md`, `docs/extending.md`, `README.md`, `docs/demo-script.md` and `docs/regulatory-reporting.md`.
- `plans/archive/demo-correctness/plan.md`: the owner decisions and the phase table.
- `plans/archive/demo-correctness/records/owner-to-decide.md` and `docs/spec/deferred.csv`.

## Change

- `docs/what-this-proves.md`: make each number true with the command beside it. Section 3 says what is still not proved: no lawyer reviewed it, no person tested it in this plan (decision D-15), no authentication and no encryption (decision D-13), no real connection. Remove each limit that this plan removed. Section 5 lists the regimes that stay set aside.
- `docs/extending.md`: change Part 1 items 5, 6 and 8 to what is left to replace. Add a recipe for a new regime if RESPA and the Military Lending Act showed the pattern.
- `docs/demo-script.md`: keep the tour at 20 minutes. Put one stop of the tour on a correction of this plan, and flag each limit at the point of use.
- `README.md` and `docs/regulatory-reporting.md`: correct each sentence that is no longer true.
- Make `docs/traceability.md` again with `python3 scripts/trace.py matrix`.
- Do not change the specification or the product code.

## Done when

- Each number in `docs/what-this-proves.md` equals the output of its command on this commit.
- No document says that a limit exists that this plan removed, or that a person tested the product.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- On December 12, 2026, the driver ran the gate above on `0e4f60e` and merged the step at `0056243`. The reader, walkthrough, context, lint and format checks passed. The full suite passed 4,947 tests and 23 subtests.
- An automated browser ran all nine stops of the 20-minute tour on a new fictional database. The Closer and Examiner routes showed the recorded disclosures and conditions for the selected loan. The loan officer's appraisal fee reached G-01 and the gate stopped the charge. The API reference loaded. See the [reader document checks](../records/z02-reader-verification.md).

## Resume notes

(none)
