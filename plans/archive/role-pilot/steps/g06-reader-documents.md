---
id: g06-reader-documents
status: done
depends_on: [k01-walk-findings]
touches:
  - README.md
  - docs/README.md
  - docs/architecture.md
  - docs/extending.md
  - docs/demo-script.md
  - docs/what-this-proves.md
  - docs/spec/issues/c20-spec-revision-1-institution-address-parameter.md
  - docs/spec/issues/c20-spec-revision-1-preprinted-waiver-code.md
  - data/reference/system_tables.d/g06-reader-documents.csv
  - tests/api/operation_roles.d/g06-reader-documents.csv
  - docs/traceability.md
  - docs/walkthrough/01-fact-pattern.md
  - docs/walkthrough/02-one-rule-ar03.md
  - docs/walkthrough/03-a-deadline-dl01.md
  - docs/walkthrough/04-a-gate-g05.md
  - docs/walkthrough/05-a-notice-n01.md
lane: none
gate: python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_ste.py docs/what-this-proves.md && python3 scripts/check_terms.py docs/what-this-proves.md && python3 scripts/check_issues.py && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T17:39:26Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Bring the reader documents up to date, and write what the product proves and what it does not

## The finding (F-21, low)

Read `plans/archive/role-pilot/reference/findings.md`, row F-21. The reader documents describe the product before this plan: eight roles, ten users, a clock that a person sets by hand, no container, no job aid.

## Read first

- `README.md`, `docs/README.md`, `docs/architecture.md`, `docs/extending.md`, `docs/demo-script.md`.
- `plans/archive/role-pilot/reference/decisions.md`, D-8, and `plans/archive/role-pilot/reference/findings.md`.
- The documents that this plan added: `docs/glossary.md`, `docs/data-dictionary.md`, `docs/openapi.json`, `docs/regulatory-reporting.md`, `docs/run-with-docker.md`, `docs/job-aids/`.
- `scripts/check_docs.py`: what the command `reader` checks. Both commands refuse a link into the folder of the plans.
- The output of `python3 scripts/trace.py coverage` and `python3 scripts/trace.py reqs`, `docs/spec/deferred.csv`, and the specification item OI-10.

## Change

- **`README.md`.** Put a part "Try it with Docker" before the quick start, with a link to `docs/run-with-docker.md`. Change the quick start to `los demo` and the start page; keep the four commands that `check_docs.py reader` looks for. Add the job aids, the Swagger page and the data dictionary to the map.
- **`docs/README.md`.** Add one line for each new document and for the folder of the job aids.
- **`docs/architecture.md`.** The roles and the users of today, the read-only role, the role file, the demonstration package, the compliance marks. Correct the count of users.
- **`docs/extending.md`.** How to add a role, a regime of the dashboard, an application of the demonstration portfolio, a job aid with its walk.
- **`docs/demo-script.md`.** Make it a short tour that uses the start page and the demonstration portfolio. Remove the step that sets the clock by hand. Point to the job aids for the detail.
- **`docs/what-this-proves.md`** (new), for a person who decides if this way of work is worth more money. Not more than two pages:
  1. The claim: a lender that is regulated enough can build a working loan origination system from the regulations.
  2. The proof, with numbers that a command gives: the count of requirements, of rules, of deadlines, of notices, of tests; the count of applications that the system test takes through; what a tester of each role can do. Name the command beside each number.
  3. What it does not prove: no lawyer reviewed it; the open questions of the owner; the items of `docs/spec/deferred.csv`; the regimes of OI-10 that the specification set aside; no real connection to another system; no authentication.
  4. What a team does next to adapt it to one institution: the decisions of `docs/institution/decisions.md`, the labels and the role matrix, and what must not change (each "must do" of the specification).
  5. What this project refused to build, and why (D-8).
- Set the two old issue files to `applied` with a "Resolution" part that names the data that exists now. Check the data first.
- No document names a path in the folder of the plans.
- **`docs/traceability.md`.** The gate runs `check_docs.py reader`, which compares this file with `python3 scripts/trace.py matrix`. Each step changes the matrix. Make it current: keep the text above `## The table` and the table heading, and put the output of `python3 scripts/trace.py matrix` as the table. Step `v02-sync-and-walk` makes it current again at the end.

## Do not change

- The generated documents (`docs/api.md`, `docs/openapi.json`, `docs/data-dictionary.md`, `docs/traceability.md`). The specification. Files outside `touches`. The `gate` command.

## Done when

- A person who reads `README.md` gets to the start page with Docker or with one command.
- The gate passes.

## Record

Date: 2026-12-08. The full `gate` command passed (exit code 0): both `check_docs.py` commands, `check_ste.py`,
`check_terms.py`, `check_issues.py`, `check_context.py` and `dev.py check` (3105 tests passed).

Decisions and facts for later steps:

- The excerpts of the five walkthrough pages are exact again. The text around them changed where the code changed.
  On the page of G-05, the old statement that the gate does not check DL-30 was false, and it is corrected.
- `docs/what-this-proves.md` gives numbers of 2026-12-08. Step `v01-system-test` adds system test cases, so the
  two system test numbers and the count of tests then need an update.
- The issue `c20-spec-revision-1-institution-address-parameter` is `applied`, but G-04 does not check
  `institution_address`. Its "Resolution" part says so.
- `dev.py check` takes more than 15 minutes on this computer.

## Resume notes

Orchestrator decision (2026-12-08): the five walkthrough pages are now in `touches`. Earlier steps changed the code that their excerpts quote. Copy each excerpt again, exactly, from its source file, and check that the text around it is still true. Do not change the source files or `check_docs.py`.

Nothing remains. See "Record".
