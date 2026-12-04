---
id: c09-notices-core
status: done
depends_on: [c02-events]
touches:
  - src/los/notices/__init__.py
  - src/los/notices/render.py
  - src/los/notices/send.py
  - src/los/notices/templates/N-01.txt.j2
  - src/los/notices/templates/N-02.txt.j2
  - src/los/notices/templates/N-03.txt.j2
  - src/los/db/schema/46_communications.sql
  - data/reference/notices.csv
  - tests/notices/test_render.py
  - tests/notices/test_send.py
  - tests/notices/test_n01_n03.py
  - docs/spec/issues/c09-notices-core-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require N-01 N-02 N-03 N-R1 N-R2 N-R3
claimed_by: ""
claimed_at: ""
evidence: "gate passed 2026-12-04: 971 tests, trace require ok for N-01 N-02 N-03 N-R1 N-R2 N-R3"
---

# Write the notice engine and the first three notices

A notice is a versioned text template and a data snapshot. The rendered text is stored and never changed. This step writes the engine, the communication record and the notices N-01 to N-03.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.10 (`COMMUNICATION`), 8 (N-01 to N-03, N-R1 to N-R3), rules AR-06 and AR-17.
- `docs/institution/decisions.md`: the agency name and address for the ECOA notice, and the review process text.
- `plans/los-poc/architecture.md`: section 11.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `data/reference/notices.csv`: rows for N-01, N-02, N-03 with the columns of architecture section 8. `event_on_send`: N-01 gives `EV-11`, N-02 gives `notice_sent:N-02`, N-03 gives `notice_sent:N-03`. Register plain types `notice_sent:<ID>` and `notice_received:<ID>` in code for every notice row.
- `src/los/db/schema/46_communications.sql`: `communication` (the attributes of specification 3.10, plus `application_id`, `content` as text, `content_sha256`, `created_by`; a trigger refuses a change of every column except `received_at` and `receipt_basis`, and those only once), `e_consent` (`party_id`, `consented_at`, `method`, `recorded_by`).
- `src/los/notices/render.py`: `render(notice_id, data) -> Rendered(text, template_version, data_snapshot)`. Jinja2 with `StrictUndefined`: a missing value is an error, not an empty space. The template version is a line `{# version: 1 #}` at the top of the template.
- `src/los/notices/send.py`: `send_notice(rt, application_id, notice_id, *, recipient_party_ids, method, by, data, sent_at=None) -> list[communication_id]`: one communication row for each recipient (N-R2: the designated recipient first, copies to the others); for `electronic` to a natural person, require an `e_consent` row dated before `sent_at`, else `ControlError` (N-R3); then record the `event_on_send` event once, with the communication IDs in the payload. `record_receipt(rt, communication_id, received_at, basis, *, by)` records `notice_received:<ID>` (for N-01 also set `received_at` in the payload of a `notice_received:N-01` event; the review window of DL-19 reads it; write in the record which event carries the receipt so that step c05 and the services agree: use EV-11 with `received_at` in the payload, recorded at receipt).
- N-01 (`@implements("N-01", "N-R1")`): `notice_of_action_data(rt, application_id, decision_id) -> dict` builds the data from the decision record: the action, the creditor name and address (parameter `institution_name` and an address parameter if the decisions give one), the ECOA notice with the parameter `ecoa_agency_name_address`, the reasons in ranked order with the label of each `DenialReason` code, the review rights text (request in writing within 30 days after receiving the notice, the review process, the independent collateral evaluation, whom to contact, the right to appear in person), and the AR-17 content when the AR-17 determination is `content_required` (agency name, address and phone, the statement that the agency did not decide, the free report within 60 days, the right to dispute, each score with factors, range, date and source). The reasons come only from the decision record: the function takes no free text (N-R1).
- N-02: the information needed, the period (parameter `incomplete_cure_days`), the statement that the application gets no further consideration if the information does not arrive. N-03: the right to a copy of all written appraisals; one sentence that this notice also satisfies the Regulation Z statement for a higher-priced mortgage loan.
- Tests with `pytest.mark.spec(...)`: for each template, one assertion for each content item that the specification lists; a missing value fails the render; two recipients give two rows; electronic delivery with no consent is refused; the stored content can not be changed; the reasons print in rank order.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c02-events: `record_event`, `register_event_type`.

## Done when

- Each required content item of N-01, N-02 and N-03 has an assertion.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require N-01 N-02 N-03 N-R1 N-R2 N-R3`. Result: 971 tests passed; 6 IDs have markers. Date: 2026-12-04.

Interfaces for later steps:

- `los.notices.render`: `render(notice_id, data) -> Rendered(text, template_version: str, data_snapshot)`; `notice_of_action_data(rt, application_id, decision_id)`, `incomplete_notice_data(rt, items_needed)`, `appraisal_notice_data(rt)`. A template is `templates/<ID>.txt.j2` with the first line `{# version: N #}`. A data key that is absent is an error.
- `los.notices.send`: `send_notice(rt, application_id, notice_id, *, recipient_party_ids, method, by, data, sent_at=None) -> list[str]`; `record_receipt(rt, communication_id, received_at, basis, *, by)`; `record_e_consent(rt, party_id, consented_at, method, *, by) -> id`; `load_notices(rt)` reads `notices.csv`. The first recipient gets the original (`is_copy = 0`).
- Receipt of N-01 (for c05 and the services): EV-11 events whose payload has `received_at` (and `receipt_basis`, `communication_id`). The EV-11 event of the send has no `received_at`. `notice_received:N-01` carries the same payload.
- Event types `notice_sent:<ID>` and `notice_received:<ID>` register at start-up for each row of `notices.csv`; `send_notice` and `record_receipt` also register them, for a runtime with no start-up hooks.
- Tables: `communication`, `e_consent` (`46_communications.sql`). `notices.csv` rows for N-01 to N-03; c10 adds rows to the same file.
- N-01 needs the parameter `institution_address`. It does not exist yet: add it in a parameters file (operator or a later step). See the issue `c09-notices-core-creditor-address-and-receipt-event`.
- `credit_decision.adverse_reasons` is read as a list of `DenialReason` codes, or of records with `code` and `rank`. Other keys are ignored (N-R1).

## Resume notes

(none)
