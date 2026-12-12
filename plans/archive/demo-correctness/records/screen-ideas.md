# Screen ideas: checkpoint D

This table maps the 15 ideas in the role-pilot container audit to automated tests and pages. These tests do not establish that a person completed a task.

| Idea | Step | Verifying tests | Page |
| --- | --- | --- | --- |
| 1. Plain rule text and citations before folded code | d01 | `tests/web/test_d01_trace_fold_draft.py::test_trace_rule_text_before_closed_code_and_test_fold` | Rule trace |
| 2. Plain open tasks, action links and roles | d02 | `tests/web/test_d02_role_task.py::test_task_purpose_review_screen_asks_officer_for_current_analysis` | Application purpose review |
| 3. Hide acts that a role cannot use | d02 | `tests/web/test_d02_hidden_direct_forms.py::test_hidden_examiner_cannot_open_or_post_direct_write_forms`; `tests/web/test_d02_two_duties.py::test_hidden_two_duties_form_requires_actual_separation_refusal_and_authorized_role` | Direct entry forms; decision |
| 4. List fees, documents, verification requests, policies and booked classification | d03 | `tests/web/test_d03_application_lists.py::test_fees_list_shows_recorded_fee`; `test_documents_list_shows_recorded_document`; `test_documents_list_shows_verification_request_and_credit_request`; `test_policies_and_booked_classification_show_recorded_items` | Application |
| 5. Stop screens name the next step and role; authority stop names the limit | d01 | `tests/web/test_d01_stop_draft.py::test_stop_decision_page_shows_office_next_step`; `tests/web/test_d01_authority_draft.py::test_authority_exposure_stop_shows_limit_and_available_role` | Decision stop |
| 6. Ask another role to resolve missing facts or a gate | d02 | `tests/web/test_d02_role_task.py::test_task_purpose_review_screen_asks_officer_for_current_analysis`; `tests/api/test_d02_role_task.py::test_task_request_office_role_is_scoped_idempotent_and_not_a_gate_clearance` | Application purpose review; role work list |
| 7. Change user link | d04 | `tests/web/test_d04_form_polish.py::test_change_user_keeps_sign_out` | Top bar |
| 8. Choose first in dropdowns; no date set in empty date cells | d04 | `tests/web/test_d04_form_polish.py::test_choose_is_the_first_empty_form_option`; `test_no_date_for_empty_date_cell` | Application forms and date tables |
| 9. Relied-on valuation state and no repeat action | d02 | `tests/web/test_d02_valuation_hidden_relied.py::test_relied_valuation_is_named_and_repeat_action_hidden` | Valuation |
| 10. Pick-lists and rate-specific fields | d04 | `tests/web/test_d04_form_polish.py::test_pick_list_demo_classification_values`; `test_pick_list_coverage_type`; `test_rate_type_fixed_and_adjustable_fields` | Booking, insurance and pricing forms |
| 11. Confirm HMDA lock and exclusion; list exclusions | d04 | `tests/web/test_d04_form_polish.py::test_confirm_hmda_actions`; `test_exclusions_page_lists_documented_reason` | HMDA register |
| 12. Sort applications, collapse determination history, show dashboard count once | d04 | `tests/web/test_d04_form_polish.py::test_sorted_application_numbers`; `test_collapse_only_adjacent_determination_events`; `test_collapse_dashboard_total_to_one_count` | Applications, history and dashboard |
| 13. Name applications behind missed legal deadlines | d03 | `tests/web/test_d03_application_lists.py::test_job_summary_names_missed_applications` | Daily job summary |
| 14. Show party contact data and current notice recipient | d03 | `tests/web/test_d03_application_lists.py::test_contact_shows_party_address_to_csr`; `test_recipient_shows_recorded_party` | Application |
| 15. Appraiser home names application number and principal applicant | d03 | `tests/web/test_d03_application_lists.py::test_recipient_appraiser_home_has_number_and_principal_applicant` | Appraiser home |

For abbreviated test names in a row, use the file named first in that row.
