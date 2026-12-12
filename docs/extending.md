# Extending the proof of concept

This page is for a team that builds a real system on this base. Part 1 lists what to replace first, and where the seam is in the code. Part 2 gives recipes to add to the product.

Nothing here is legal advice. No lawyer reviewed the specification or the code. A real system needs its own legal review.

## Part 1: what to replace first

The proof of concept has no login security, no encryption of data at rest, no real document storage and no interfaces to other systems. Replace these before anything else.

### 1. Authentication and roles

**The gap.** The screens keep the user ID in a signed cookie. The API reads it from the header `X-LOS-User`. Both are claims, not proof. Any client can send any user ID. The cookie signing key is not a secret that a real system can use.

**The seam.**

- `src/los/web/deps.py`: the functions `sign` and `unsign`, and the dependency `UserDep`. These read the cookie.
- `src/los/api/app.py`: the constant `USER_HEADER` and the code that reads it.
- `src/los/operations/registry.py`: `call_operation` takes a user ID, loads the user and checks the roles. This is the one point where identity enters the product. Keep its contract (a user with `user_id`, `display_name` and `roles`) and put a real identity provider in front of it.
- `data/seed/00-institution/users.csv` and the table `app_user`: the demonstration users. Replace them with the identity and role data of the institution.

Keep the controls that already exist: the role check on each operation, the separation of duties in `src/los/controls.py`, and the dual approval of parameter changes.

### 2. Encryption of tax IDs

**The gap.** The attribute `tax_id` of a party is stored as plain text in the fact table. The catalog says it must be encrypted and masked in all displays (requirement 177).

**The seam.** The attribute is a row in `data/reference/attributes.csv`. All writes go through `FactStore.set` in `src/los/facts.py`, and all reads through `FactStore` or the generated views (`src/los/db/views.py`). Encrypt in `FactStore.set` for the attributes that the catalog marks, decrypt in the read path, and mask in the screens. Add a catalog column for "encrypted" so that the catalog decides which attributes are encrypted.

### 3. Document storage

**The gap.** A document is a row that records its type and its source. The product does not store the file. It has no virus scan, no retention hold and no access control on the content.

**The seam.** `src/los/operations/documents.py` and the table `document`. Put the file in an object store or a document system. Keep the document ID as the link that facts use in `supporting_document_id`. Retention periods are computed by `src/los/retention.py` from `data/reference/retention_rules.csv`.

### 4. A real database

**The gap.** SQLite in one file, one writer.

**The seam.** `src/los/db/connection.py` opens the connection. The schema is in the files of `src/los/db/schema/`. The SQL uses parameters and standard constructs. Move the SQL files and the triggers (the fact table refuses a delete and refuses most updates) to the new database, and keep the same checks. The tests in `tests/db/` show what the schema must do.

### 5. The Loan Estimate and Closing Disclosure forms

**The gap.** The product shows modeled Loan Estimate and Closing Disclosure content in a demo layout. It calculates tolerances and cash to close. The deferred issues describe limits on conditional content and evidence. Requirement 119 supplies HMDA cost fields from supported Closing Disclosure evidence.

**The seam.** `src/los/services/disclosures.py` handles disclosure evidence. The notice templates are `src/los/notices/templates/N-08-LE.txt.j2` and `src/los/notices/templates/N-08-CD.txt.j2`. Review the content, calculations and conditional evidence with counsel before adding official layouts. The timing logic (DL-01 to DL-07b) is in `src/los/deadlines/`. Keep the events that the send records, because the deadline engine reads them.

### 6. The HMDA code mapping

**The gap.** The register row is built from the facts, but the mapping from the product codes to the codes of the HMDA file format is only partial. Requirements 106, 107, 110, 111, 113 and 116 to 118 remain deferred. Requirement 120 defers the full exclusion tests. The supported cost fields in requirement 119 are built, subject to their evidence limits.

**The seam.** `build_row` in `src/los/reports/hmda.py`. The code sets in `data/reference/code_sets.csv` have the columns `external_scheme` and `external_code`. That is where a mapping to an external code belongs. Add the missing attributes with the recipe in Part 2, then fill the mapping.

### 7. A portfolio query for the lending limit

**The gap.** The lending limit rule reads `existing_exposure` as a fact on each party. In a real system, the exposure comes from the loan book.

**The seam.** `src/los/rules/ar15_lending_limit.py`. The rule reads the exposure only through its rule context. Replace the source of the fact: write a service that computes the exposure of a party and its related parties from the portfolio, and records it as a derived fact. The rule does not change. The parameters `lending_limit_base` and `internal_hold_limit_pct` come from `data/reference/parameters/`.

### 8. CECL and reporting

**The gap.** The CECL loss calculation (requirements 189, 191 to 194), the Call Report and capital items (216, 218, 221, 223 to 225), and a few others are not built. `docs/spec/deferred.csv` lists each one with the reason.

**The seam.** Each deferred ID has a row in `docs/spec/deferred.csv`. Add the attributes, rule or report, and tests that name the ID. Remove its deferral when the product meets the requirement. Run `python3 scripts/trace.py reqs --strict` to check the requirement dispositions and `python3 scripts/trace.py coverage --strict` to check rule and acceptance markers.

### Also

- **The clock.** The demonstration clock (`clock.set`) is for demonstrations. Remove the operation from a real system, or limit it to a test environment.
- **The seed data.** The ten scenarios in `data/seed/` and the portfolio in `data/demo/` are fictional. Do not load them in production.
- **The credit bureau.** The product has a fictional simulator (`docs/institution/decisions.md`, P-14). Replace it with a connection to a consumer reporting agency.
- **The institution answers.** `docs/institution/decisions.md` holds the working answers to the questions that the specification leaves to the institution. A real institution decides these. Each is a parameter or a code in `data/reference/`.

## Part 2: recipes

Each recipe says which files to change and how to check. After a change to a Markdown file, a memory, a plan or a script, run `python3 scripts/check_context.py`. After a code change, run `python3 scripts/dev.py check`.

### Add an attribute

1. Add a row to a new file `data/reference/attributes.d/<your-id>.csv`. Use the columns of `data/reference/attributes.csv`: `entity`, `attribute`, `type`, `code_set`, `obligation_class`, `spec_id`, `spec_section`, `label`, `help`.
2. If the type is `Code`, add the code set in `data/reference/code_sets.d/<your-id>.csv`.
3. Run `python3 scripts/dev.py los load --reset`. The forms, the views and the fact store now know the attribute.
4. Add a test that records and reads a value. The attribute needs no other code.

### Add a rule

1. Write one module `src/los/rules/arNN_<name>.py`. Start from `src/los/rules/ar03_reg_z_coverage.py`. It has a docstring with the rule text, the outcome constants, a tuple `OUTCOMES`, and one function with `@rule(...)` and `@implements(...)`.
2. Read data only through the rule context. Read thresholds with `ctx.param("name")`. Never import the database.
3. Add the parameters in `data/reference/parameters/<your-id>.csv` and the attributes as above.
4. Write a test file in `tests/rules/` that has the same number as the rule (see `tests/rules/test_ar03.py`). Test each row of a decision table and each boundary value on both sides. Mark the file with `pytest.mark.spec("AR-NN")`.
5. Run `python3 scripts/check_rule_reads.py`. It fails if the rule reads something that is in no catalog file.

### Add a deadline

1. If the deadline is a day count from an event, add a row to a new file in `data/reference/deadline_rules/`. The columns are `spec_id`, `title`, `trigger`, `stops_on`, `applies_when`, `method`, `days`, `calendar`, `obligation_class`, `cite` and `part_i`. `days` is a number or the name of a parameter. `calendar` is `CD`, `BD-G`, `BD-P` or `REG-B`.
2. If a row cannot say it, write a function with `@deadline("DL-NN")` in `src/los/deadlines/`.
3. Test it in `tests/deadlines/`. Mark the test with the ID.

### Add a notice

1. Add a row to `data/reference/notices.csv`: `spec_id`, `title`, `template`, `cite`, `event_on_send`, `event_on_receipt` and `retention_class`.
2. Write the text template `src/los/notices/templates/<ID>.txt.j2`. A template does not decide anything: the data decides. A notice is stored as sent and never changes.
3. Write a test that looks for each content item that the specification requires. See `tests/notices/test_n04_n11.py`.

### Add a gate

1. Write a function with `@gate("G-NN")` in `src/los/workflow/gates/`. See `src/los/workflow/gates/g05_g07.py`. It takes the runtime and the application ID and returns a result with `passed` and a list of blockers. Each blocker has a code, a plain text and the specification ID behind it.
2. A gate never raises for a business reason. An `indeterminate` determination that the gate reads is a blocker.
3. Call the gate from the service or the process function that does the act. Raise `GateBlocked` so that the API answers 409 with the blockers.
4. Test the passed case and each blocker.

### Add an operation (and so an API route)

1. Add a function with `@operation(name, method, path, summary=..., roles=..., body=...)` to a module in `src/los/operations/`. Write the name, the method, the path and each keyword value as plain text: the check script reads the source and does not run it.
2. Keep it thin. Call one service function with `by=call.user["user_id"]`. Hold no rule.
3. Write a test in `tests/api/` that calls the operation over HTTP with no screen. Mark it with `pytest.mark.operation("area.verb")`. A command needs a test of the success and a test of one refusal.
4. Run `python3 scripts/check_api_parity.py`. The API route exists with no more work.
5. Make the table in `docs/api.md` again: `python3 scripts/check_api_parity.py table`.

### Add a screen

1. Make sure an operation gives the data and the act. If not, add the operation first (see above).
2. Add a module in `src/los/web/routes/` with a `router`. Add `NAV = [("Label", "/path", roles, "description")]` if it has a page that the home page lists. The app finds the module by itself.
3. Call operations with `operate(request, "area.verb", ...)`. Do not import the database or any other part of the product. The parity check fails if you do.
4. Add the template in `src/los/web/templates/<area>/` that extends `base.html`.
5. When an outcome is not `ok`, show the message at its field and show the blockers with their specification IDs. Never show a stack trace.
6. Test it with `fastapi.testclient.TestClient`. See `tests/web/`.

### Change a parameter

1. For a change in force at one institution, use the screen `/admin/parameters` (or the operations `parameters.propose` and `parameters.approve`). A second administrator must approve the change. It is effective-dated and logged (IC-7).
2. For a new default value in the repository, edit the row in `data/reference/parameters/` and add a row with a new `effective_from` date. Do not edit the old row: the history must stay.
3. No code has the value. Rules read it with `ctx.param("name")`, so no rule changes. `docs/walkthrough/07-a-change-in-the-law.md` shows an example.

### Add a role

1. Add a row to `data/reference/roles.csv`: `role`, `label`, `read_only` (`Y` or `N`), `description` and `sort_order`.
2. Add a demonstration user in `data/seed/00-institution/users.csv`.
3. Add the role code to `roles=` of each operation that the role can call. Add it to the role lists of the screens in `src/los/web/routes/`.
4. Update the expected roles of the tests. For a new operation, add a row in your own file in `tests/api/operation_roles.d/`. Its `README.md` gives the form.
5. Add one sentence on the work of the role to `WORK` in `src/los/web/routes/start.py`.
6. If the role gets its own tile and job aid, add it to `ROLE_AIDS` in `src/los/web/routes/help.py`. If not, the role uses the job aid for the other roles.
7. Add the term to `data/reference/terms.csv`. Make the glossary again: `python3 scripts/check_terms.py --write-glossary`.
8. If the role has its own work list, add it to `src/los/reports/worklists.py`.
9. Record the decision in `docs/institution/decisions.md`. Run `python3 scripts/dev.py check`.

A role that only reads has `read_only` set to `Y`. Then the product refuses each `POST` operation for it.

### Add a regulatory regime

RESPA and the Military Lending Act show the pattern for bounded origination coverage. Start with a reviewed specification and explicit exclusions. Add the facts and evidence, applicability rules, duties, deadlines and gates that the regime needs. Add operations and tests for each supported path and missing-evidence case. Record unresolved readings for the owner and counsel. Then add the regime to the dashboard as follows.

### Add a regime of the dashboard

1. Add a row to `data/reference/regimes.csv`: `regime_id`, `label`, `short_label`, `regulator`, `citation`, `rules`, `deadlines` and `sort_order`. Write "to verify" when the specification does not name the regulator.
2. Check each rule of the regime. Make sure that `data/reference/regime_outcomes.csv` has a row for each outcome. The column `applies` is `Y`, `N` or `Unknown`. An `indeterminate` outcome is `Unknown`.
3. If a gate holds a condition of the regime, check how `src/los/reports/regimes.py` reads the gates.
4. Run `python3 scripts/dev.py test tests/reports/test_regimes.py tests/api/test_regimes.py`.
5. Record the decision in `docs/institution/decisions.md`.

The dashboard, the compliance file and the home pages read the file, so no screen changes. A regime that the specification set aside also needs its rules, data and gates first.

### Add an application to the demonstration portfolio

1. Add a file `data/demo/portfolio/<nn>-<name>.json`. It is a list of steps in the order of the time.
2. Give each step `at` (the time of the demonstration clock), `user` and `op` (the operation). Add `path`, `query`, `body`, `save` or `expect` when necessary.
3. Use the users who have the correct role for each act. `save` keeps a value of the answer. `{name}` uses it in a later step.
4. Use only invented names, addresses and tax IDs.
5. Run `python3 scripts/dev.py los demo --reset`. A step with an answer that you did not expect ends the run with a message.
6. Add what the application must show to `tests/demo/test_portfolio.py` or `tests/demo/test_compliance_marks.py`.
7. Run each walk again, because the application numbers follow the time of each application.

The package calls operations only. Do not write a row into the database to make a state.

### Add a job aid with its walk

1. Write `docs/job-aids/Job Aid-<Role>.md` in the form of the job aids that exist.
2. Write the walk `docs/job-aids/walks/<role>.json`. Use one task for each task of the job aid. `docs/job-aids/README.md` gives the actions.
3. Name each image of the walk in the job aid.
4. Run `python3 scripts/dev.py run -- python tools/capture_screens.py --walk <role>`. It runs the walk in a browser and stores the images.
5. Run `python3 scripts/dev.py run -- python tools/capture_screens.py --check`.
6. Run `python3 scripts/check_ste.py docs/job-aids` and `python3 scripts/check_terms.py docs/job-aids`.
7. If a role must open the job aid by itself, add it to `ROLE_AIDS` in `src/los/web/routes/help.py`.

Do not make an image by hand. If the product is wrong, repair the product. Do not hide the defect in the walk.

## Part 3: keep the traceability

Each new rule, deadline, gate or notice needs a specification ID in code or data, and a test that names it. Run `python3 scripts/trace.py coverage --strict`. If the specification is wrong, silent or unclear, write an issue file in `docs/spec/issues/` and build the more restrictive reading. See `docs/spec/README.md`.
