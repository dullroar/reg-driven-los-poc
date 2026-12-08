# Screen text repairs (step `r02-screen-text`)

Tests: `tests/web/test_new_eyes_repairs.py` (called "web test" below) and the files that each line names.

| No. | Test | Repair | Files |
| --- | --- | --- | --- |
| 1 | web test: `test_a_missing_fact_shows_as_words` | A new function puts a stored reference into "Not known: label (subject)". The AR-17 list of report IDs shows as a count. The stored text does not change. | `web/missing.py`, `web/routes/applications.py`, `web/routes/compliance_file.py` |
| 2 | web test: the two compliance file tests | The compliance file uses the same outcome labels as the application page. | `web/routes/compliance_file.py`, `web/templates/compliance_file/show.html` |
| 3 | web test: `test_the_edit_page_and_the_reason_of_a_field_have_no_technical_name` | The edit page has the name of the record as title. The reason page shows sentences, not a table row. | `web/templates/forms/edit.html`, `web/routes/facts.py` |
| 4 | web test: `test_the_notice_with_no_decision_says_what_is_wrong` | The error is a plain sentence. | `operations/notices.py` |
| 5 | `tests/api/test_new_eyes_repairs.py`; web test: `test_each_sent_notice_line_has_its_date` | `names.resolve` gives the name of a variant of a deadline. The two N-03 lines could not be reproduced as a fault: each line already shows its date. | `operations/names.py`, `web/deps.py` |
| 6 | web test: `test_no_screen_has_the_token_ok` | The token is removed from the decision and closing screens. | `web/templates/decision/`, `web/templates/closing/` |
| 7 | web test: `test_confirmed_reasons_show_only_for_a_denial_and_a_counteroffer` | The line shows only for `deny` and `counteroffer`. | `web/templates/decision/show.html`, `web/templates/compliance_file/show.html` |
| 8 | web test: `test_the_daily_job_summary_shows_zero` | The summary shows 0. | `web/templates/admin/index.html` |
| 9 | web test: `test_the_help_page_links_to_a_glossary_that_opens` | A new page `/help/glossary` shows `docs/glossary.md`. | `web/routes/help.py` |
| 10 | `tests/api/test_reports.py`: `test_overrides_and_board` | New column `determination_override.requested_at`. The report gives the date of the request and the date of the approval. | `db/schema/30_determinations.sql`, `rules/determinations.py`, `operations/determinations.py`, `reports/board.py`, `web/routes/reports.py` |
| 11 | web test: `test_the_board_report_has_the_three_parts` | The report has three parts. An empty part has a sentence. | `web/templates/reports/board.html` |
| 12 | web test: `test_a_parameter_change_records_and_shows_its_source`; `tests/api/test_parameters.py` | New required field `source` and column `parameter_change.source`. The new version stores it. A loaded version shows "Loaded from the reference data". | `params.py`, `operations/parameters.py`, `db/schema/20_parameters.sql`, `web/routes/admin.py`, `web/templates/admin/parameter.html`, `api/openapi.py` |
| 13 | web test: `test_the_decision_forms_put_each_item_on_its_own_line` | The order in the HTML was correct. The style sheet did not stack the form, so a label showed after the box before it. | `web/static/decision.css` |

All paths in "Files" are below `src/los/`. The new columns are described in `data/reference/system_tables.d/r02-screen-text.csv`.

## For the orchestrator

- `test-cases/cases.py` proposes a change of `institution_name` with no `source`. The step makes `source` required, so that case now gets a refusal. `test-cases/` is not in `touches` of this step. A step that names `test-cases/` must add `source` to that call.
- A database that was made before this step does not have the two new columns. Make it again (`los demo --reset`).

## Seen and not repaired

- A help page of a job aid shows the HTML comments of the checks (`<!-- check_ste: ... -->`) as text. The glossary page removes them. This is not a finding of this step.
