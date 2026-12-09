---
id: h02-feedback
status: done
depends_on: [h01-start-page, c07-appraiser-desk]
touches:
  - src/los/db/schema/61_feedback.sql
  - src/los/services/feedback.py
  - src/los/operations/feedback.py
  - src/los/operations/registry.py
  - src/los/web/routes/feedback.py
  - src/los/web/templates/feedback
  - src/los/web/templates/base.html
  - tests/api/test_feedback.py
  - tests/api/test_operation_roles.py
  - tests/web/test_feedback.py
  - tests/web/test_text_feedback.py
  - tests/db/test_schema.py
  - data/reference/system_tables.d/h02-feedback.csv
  - tests/api/operation_roles.d/h02-feedback.csv
  - tests/api/test_roles.py
lane: none
gate: python3 scripts/dev.py test tests/api tests/web tests/db && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T05:44:33Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Let a tester write feedback on each page, and let the administrator get it as a file

## Why

The purpose of the pilot is to learn what is wrong or not clear. A tester who is not technical has no account on GitHub. The product must take the feedback at the place where the tester is.

This step is useful and not necessary (decision D-8).

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`.
- The record of step `c01-roles`: the mark that lets a read-only role call one `POST` operation.
- One schema file in `src/los/db/schema/` and `src/los/db/schema.py` for how a table is made. `src/los/web/templates/base.html`.

## Change

- Write the tests first.
- Add a table `feedback` in `src/los/db/schema/61_feedback.sql`: an ID, the time of the computer, the demonstration time, the user, the roles of the user, the address of the page, the application if the page has one, and three texts: what the person did, what the person expected, what the product did. Add a kind: `problem`, `not clear`, `idea`.
- Add the operations `feedback.record` (`POST`, each role, with the mark that allows a read-only role) and `feedback.list` (`GET`, roles `administrator` and `compliance`).
- Each page has a link "Give feedback" in the footer. It opens a short form with the three texts and the kind. The form knows the page that the person came from. After the save, the person goes back to that page with the message "Thank you. Your feedback is recorded."
- Add a page that lists the feedback for the administrator, with a link "Download as a file". The file is CSV with a header line, in UTF-8.
- The form says in one sentence that the person must not type real personal data of a customer.
- Update the table of the role test (`tests/api/test_operation_roles.py`) for the one operation that the examiner may call.

## Do not change

- The rule that the examiner changes no data of a loan. Files outside `touches`. The `gate` command.

## Done when

- A test proves that the examiner records feedback and can call no other `POST` operation.
- The gate passes.

## Record

2026-12-07, attempt 2. The gate passes.

Command: `python3 scripts/dev.py test tests/api tests/web tests/db && python3 scripts/check_api_parity.py && python3 scripts/dev.py check`

Result: exit code 0. The tests of `tests/api`, `tests/web` and `tests/db`: 1021 pass. `check_api_parity`: 0 problems. `check`: lint passes and 2848 tests pass.

Decisions that later steps need:

- `feedback.record` is the one `POST` operation that the examiner may call (decision D-1). `tests/api/test_roles.py` fails if a second operation gets the exception.
- The other decisions are under "Resume notes", "Facts that later steps need".

## Resume notes

Closed on 2026-12-07 by attempt 2. No work remains. The notes below are the history of attempt 1.

2026-12-07. The work of the step is complete and committed. The gate does not pass, because one file that must change is not in `touches`.

**Failed check.** Two tests of `tests/api/test_roles.py`:

- `test_the_examiner_is_refused_on_each_post_operation` expects that the examiner is refused on each `POST` operation. `feedback.record` must accept the examiner.
- `test_a_post_operation_can_allow_a_read_only_role` expects that no operation has the mark `read_only_allowed`. Its text says that the mark is for a later step. This is that step.

**Necessary decision (orchestrator).** Add `tests/api/test_roles.py` to `touches` of this step. No step that runs in parallel is known to need it; check this before the change.

**What remains after that.** Make these two changes in the test, then run the gate. The changes were not run, because the file is outside `touches`.

In `test_the_examiner_is_refused_on_each_post_operation`, replace the first line of the function with:

```python
    # The one exception records feedback about a page. `tests/api/test_feedback.py` proves it.
    posts = [op for op in all_operations() if op.method == "POST" and op.name != "feedback.record"]
```

In `test_a_post_operation_can_allow_a_read_only_role`, replace the docstring and the first `assert` with:

```python
    """Only the feedback operation has the mark."""
    assert [op.name for op in all_operations() if op.read_only_allowed] == ["feedback.record"]
```

If the driver starts the step again from the plan head, keep the commit of this branch, or do the work again.

**Results on 2026-12-07.**

- `python3 scripts/dev.py check`: lint passes; 2829 tests pass, 2 tests fail (the tests above).
- `python3 scripts/check_api_parity.py`: 0 problems.
- `python3 scripts/check_context.py`: passes.
- The tests of the gate take about 15 minutes, and the gate runs them two times.

**Facts that later steps need.**

- The mark `read_only_allowed` now comes from the list `READ_ONLY_POSTS` in `src/los/operations/registry.py`. The argument of `@operation` is removed. Cause: `scripts/check_api_parity.py` refuses an argument that it does not know, and the script is not in `touches`.
- The link on the list page is "Download as a CSV file", not "Download as a file". The check of terms refuses "file" alone.
- The form says "Do not type the personal data of a real person." The check of terms refuses "customer".
- The codes of the kind are `problem`, `not clear` and `idea`.
- A person writes one text or more. Each text has 4000 characters or less.
- The page of the list is `/feedback/list`. The roles Administrator and Compliance have the navigation entry "Feedback".
- A person with no role sees the link. The page then tells the person to choose a job role.
- The error page of `src/los/web/app.py` and the Swagger page do not use `base.html`. They have no link "Give feedback".
- In the CSV, a cell that starts as a spreadsheet formula gets an apostrophe in front.
- `tests/db/test_schema.py` did not need a change.
- `docs/api.md`, `docs/openapi.json` and `docs/data-dictionary.md` were not made again (step `v02-sync-and-walk`).

### Orchestrator decision, 2026-12-07 (after attempt 1)

`tests/api/test_roles.py` is now in `touches`. Make the two changes that attempt 1 wrote above: decision D-1 gives the examiner one exception, `feedback.record`, and no other. Keep each test exact (a list equal to `["feedback.record"]`), so that a second exception fails. Then run the gate.
