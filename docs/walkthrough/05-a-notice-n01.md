# A notice: N-01, the notice of action taken

This page follows one notice from the credit decision to the stored text. After you read it, you can find where the product keeps the reasons of a decision, how it turns them into the text of notice N-01, how it stores the text that went out, and how the receipt of the notice starts the review window. You can also find the tests that prove each content item of the notice.

## The thread

The specification is `docs/spec/regulation-driven-loan-origination-requirements.md`. Part II section 8 defines N-01 as the "Notice of action taken (combined ECOA, FCA, FCRA)". Its required content is: a statement of the action, the creditor name and address, the ECOA anti-discrimination notice that names the Farm Credit Administration, the specific principal reasons, the right to request a review in writing "within 30 days after receiving the notice", the review process, and the AR-17 content when a consumer report was used. Rule N-R1 adds: "N-01 is generated from the decision record. Reasons print in ranked order and may not be edited as free text."

1. **The reasons are codes in the decision record (section 3.11, `adverse_reasons`; requirement 023).** Section 3.11 says that the reasons are "specific, principal reasons actually relied on, ranked", from the code set `DenialReason`. `record_decision` accepts only codes of that set and gives each code its rank from the order of the list. It then stores the list as the fact `adverse_reasons` of the `credit_decision` entity.

Source: `src/los/workflow/decision.py`

```python
def _reasons(rt: Runtime, reasons: Iterable[str]) -> list[dict[str, Any]]:
    ranked = list(reasons)
    for code in ranked:
        if not rt.catalog.has_code(DENIAL_REASON_SET, code):
            raise FactError(f"'{code}' is not a code of the code set {DENIAL_REASON_SET}.")
    if len(set(ranked)) != len(ranked):
        raise FactError("A reason can be named only once.")
    return [{"rank": rank, "code": code} for rank, code in enumerate(ranked, start=1)]
```

2. **The notice reads the codes again (N-R1).** The notice does not trust the stored record. `_ranked_reasons` checks each code against `DenialReason` a second time and sorts by rank. It reads only the keys `code` and `rank`. A free text key in the record is not read, so a person cannot add free text to the reasons. The notice uses the reason's specific mapped wording if present, or its catalog label otherwise. A score factor is not itself a decision reason unless the creditor adopted it.

Source: `src/los/notices/render.py`

```python
def _ranked_reasons(rt: Runtime, raw: Any) -> list[dict[str, Any]]:
    """Return `[{rank, code, label}]` in rank order. Only codes of `DenialReason` are accepted (N-R1).

    An item is a code, or a record with `code` and `rank`. Any other key of a record (a free text, for
    example) is not read. A list of codes has the rank of its order.
    """
    items = list(raw) if isinstance(raw, list) else []
    entries: list[tuple[int, int, str]] = []
    for position, item in enumerate(items, start=1):
        code = item.get("code") if isinstance(item, dict) else item
        rank = item.get("rank", position) if isinstance(item, dict) else position
        if not isinstance(code, str) or not rt.catalog.has_code("DenialReason", code):
            raise FactError(f"'{code}' is not a code of the code set DenialReason.", spec_ids=("N-R1",))
        entries.append((int(rank), position, code))
    from los.denial_reasons import REASONS

    labels = {value.code: value.label for value in rt.catalog.codes("DenialReason")}
    labels.update({code: entry.notice_text for code, entry in REASONS.items() if entry.notice_text})
    return [{"rank": rank, "code": code, "label": labels[code]} for rank, _position, code in sorted(entries)]
```

3. **One function builds all the data of the notice (N-01, N-R1).** `notice_of_action_data` takes the application ID and decision ID, and can take the exact borrower recipient. It rejects a decision or recipient from another application. Each value comes from a fact, a parameter or a determination. The creditor name and address come from the parameters `institution_name` and `institution_address`. The specification marks `institution_address` **[P]**, an institution choice, and says: "If it is not set, no N-01 is produced." The function stops with `ControlError` in that case. The AR-17 content comes from the AR-17 determination. An absent or `indeterminate` AR-17 determination stops the notice (DT-1). The decision and recipient evidence together select the credit reports and scores that the notice may print.

Source: `src/los/notices/render.py`

```python
@implements("N-01", "N-R1")
def notice_of_action_data(
    rt: Runtime, application_id: str, decision_id: str, *, recipient_party_id: str | None = None
) -> dict[str, Any]:
    """Build the data of N-01 from the decision record. It takes no free text (N-R1).

    Stops with `FactError` when the decision, or a value that the notice prints, is not on file. Stops with
    `ControlError` when the creditor address is not set or the AR-17 determination blocks (DT-1).
    """
    row = rt.conn.execute("SELECT application_id FROM credit_decision WHERE id = ?", (decision_id,)).fetchone()
    if row is None or row["application_id"] != application_id:
        raise FactError(f"The decision '{decision_id}' does not belong to the application '{application_id}'.")
    decisions = rt.conn.execute("SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)).fetchall()
    if len(decisions) > 1:
        times = {item["id"]: rt.store.get("credit_decision", item["id"], "decided_at") for item in decisions}
        if all(times.values()) and times[decision_id].value < max(item.value for item in times.values()):
            raise ControlError("Send the notice of action of the latest decision.", spec_ids=("N-01",))
    from los.notices.send import recipients_of  # Local import avoids the send/render dependency cycle.

    recipients = recipients_of(rt, application_id)
    recipient = recipient_party_id if recipient_party_id is not None else recipients[0]
    if recipient not in recipients:
        raise FactError("The notice recipient is not a borrower recipient of this application.")
    decision = _fact(rt, "credit_decision", decision_id, "decision")
    reasons: list[dict[str, Any]] = []
    if decision in ADVERSE_DECISIONS:
        reasons = _ranked_reasons(rt, _fact(rt, "credit_decision", decision_id, "adverse_reasons"))
        if not reasons:
            raise FactError("An adverse decision needs at least one principal reason (N-01).", spec_ids=("N-R1",))
    from los.deadlines.engine import checked_trid_clock

    legacy_days = int(_param(rt, "review_request_days"))
    review_days = checked_trid_clock(rt, "DL-19", rt.clock.today(), legacy_days)
    if review_days is None:
        raise ControlError("The dated review request clock needs review.", spec_ids=("DL-19",))
    return {
        "action_statement": _ACTION_STATEMENTS[decision],
        "creditor_name": _creditor_name(rt),
        "creditor_address": _param(rt, "institution_address"),
        "ecoa_agency_name_address": _param(rt, "ecoa_agency_name_address"),
        "review_request_days": review_days,
        "reasons": reasons,
        "consumer_report": (
            _consumer_report_content(rt, application_id, decision_id, recipient, recipients)
            if decision in ADVERSE_DECISIONS
            else None
        ),
    }
```

4. **The template holds the words (section 8, N-01).** The template is a Jinja2 text file. Each content item of section 8 is one block of the template. The first line holds the version of the template. `render` in `src/los/notices/render.py` reads that version and stores it with the text. The Jinja2 environment uses `StrictUndefined`. A value that the data lacks is an error, not an empty space, so a notice with a blank in it does not go to an applicant. The template is listed in `data/reference/notices.csv`, with its citations, the event of the send (`EV-11`) and the retention class (`ecoa_notice`).

Source: `src/los/notices/templates/N-01.txt.j2`

```text
{# version: 1 #}
NOTICE OF ACTION TAKEN

Creditor: {{ creditor_name }}
Address: {{ creditor_address }}

ACTION TAKEN
{{ action_statement }}

{% if reasons %}
PRINCIPAL REASONS FOR THIS ACTION
{% for reason in reasons %}
{{ reason.rank }}. {{ reason.label }}
{% endfor %}

{% endif %}
EQUAL CREDIT OPPORTUNITY NOTICE
The Federal Equal Credit Opportunity Act prohibits creditors from discriminating against credit applicants on the basis of race, color, religion, national origin, sex, marital status or age (if the applicant can enter into a binding contract). It also prohibits discrimination because all or part of the applicant's income comes from a public assistance program. It also prohibits discrimination because the applicant has in good faith used any right under the Consumer Credit Protection Act. The Federal agency that administers compliance with this law for this creditor is: {{ ecoa_agency_name_address }}

YOUR RIGHT TO A REVIEW
You may ask for a review of this action. You must make your request in writing. You must make it within {{ review_request_days }} days after you receive this notice.
How the review works: The credit review committee of {{ creditor_name }} reviews the action. The committee does not include the person who made the decision. As part of the review, an independent evaluation of the collateral is made.
Whom to contact: Send your written request to {{ creditor_name }} at the address above. Address it to the credit review committee.
You have the right to appear in person before the credit review committee.
```

5. **The text that went out is stored and never changed (section 3.10, `COMMUNICATION`; N-R2).** `send_notice` in `src/los/notices/send.py` renders and stores the text for each recipient. For an adverse notice this preserves the correct scope of the report and score information. It writes one `communication` row for each recipient. The first recipient gets the original and the others get copies (`is_copy`), as N-R2 says. Each row keeps the exact text, a SHA-256 hash of the text, the version of the template and the data snapshot. So the product can show the notice again as it went out, even when a fact or the template changes later. For electronic delivery, the transaction checks recipient-specific agreement and applicable consent evidence before it inserts any rows. Linked evidence IDs are stored with each new communication. One event then records the send. Older communication rows remain readable.

Source: `src/los/notices/send.py`

```text
    rendered_by_recipient = {
        party_id: render(notice_id, data if data_by_recipient is None else data_by_recipient[party_id])
        for party_id in recipients
    }
    ids = [new_id() for _ in recipients]
    with transaction(rt.conn):
        evidence = {
            party_id: _delivery_evidence(rt, application_id, party_id, notice_id, when)
            if method == "electronic"
            else []
            for party_id in recipients
        }
        for index, (communication_id, party_id) in enumerate(zip(ids, recipients, strict=True)):
            rendered = rendered_by_recipient[party_id]
            rt.conn.execute(
                "INSERT INTO communication (communication_id, application_id, template_id, template_version,"
                " recipient_party_id, is_copy, method, sent_at, e_consent_id, content, content_sha256,"
                " data_snapshot, retention_class, created_at, created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    communication_id,
                    application_id,
                    notice_id,
                    rendered.template_version,
                    party_id,
                    0 if index == 0 else 1,
                    method,
                    when.isoformat(),
                    None,
                    rendered.text,
                    hashlib.sha256(rendered.text.encode("utf-8")).hexdigest(),
                    json.dumps(rendered.data_snapshot, sort_keys=True),
                    row["retention_class"],
                    now.isoformat(),
                    by,
                ),
            )
            rt.conn.executemany(
                "INSERT INTO communication_electronic_evidence VALUES (?, ?)",
                ((communication_id, evidence_id) for evidence_id in evidence[party_id]),
            )
```

6. **A test looks for each content item (section 8, N-01).** The architecture requires one test for each template that looks for every content item of section 8. The test file is `tests/notices/test_n01_n03.py`. Its fixture stores the reasons with `credit_history` at rank 2 and `repayment_capacity` at rank 1. Another test in the same file proves that "1. Repayment capacity" prints before "2. Credit history". A third test stores the text "failed to score" as a reason and expects `FactError`: section 3.11 names that wording as a reason that is not specific.

Source: `tests/notices/test_n01_n03.py`

```python
@pytest.mark.spec("N-01")
def test_n01_has_every_required_content_item(app_rt):
    text = text_of(app_rt)
    assert "Your application for credit was denied." in text  # statement of action
    assert "Demonstration Farm Credit, ACA" in text and ADDRESS in text  # creditor name and address
    assert "Equal Credit Opportunity Act" in text  # the anti-discrimination notice
    assert "Farm Credit Administration" in text  # the agency that administers it
    assert "Repayment capacity" in text  # a principal reason
    assert "may ask for a review" in text
    assert "in writing" in text and "within 30 days after you receive this notice" in text
    assert "independent evaluation of the collateral" in text
    assert "Whom to contact" in text
    assert "appear in person before the credit review committee" in text
    assert "consumer report" not in text.lower()  # no report used: no AR-17 content
```

7. **The receipt starts the review window (section 6.2, EV-11; section 7.2, DL-19).** Section 6.2 says that two EV-11 events can exist: one for the send, with no `received_at`, and one for the receipt, with `received_at` and `receipt_basis` in the payload. The send stops DL-08 and DL-18. The receipt starts DL-19, the 30 days in which the applicant can ask for a review. Revision 2 of the specification reads DL-19 so that the clock counts from `received_at` and a send alone does not start it; this reading is marked **[U]**. `record_receipt` in `src/los/notices/send.py` records the receipt once and, for N-01, also writes the EV-11 receipt event. The test below proves the two events.

Source: `tests/notices/test_n01_n03.py`

```python
@pytest.mark.spec("N-01")
def test_n01_send_records_ev11_and_receipt_records_ev11_with_received_at(app_rt):
    data = notice_of_action_data(app_rt, APP, DECISION)
    (communication_id,) = send_notice(
        app_rt, APP, "N-01", recipient_party_ids=["P1"], method="us_mail", by="u1", data=data
    )
    (sent,) = events_of(app_rt, APP, "EV-11")
    assert "received_at" not in sent.payload
    received = datetime(2027, 3, 4, 12, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))
    record_receipt(app_rt, communication_id, received, "actual", by="u1")
    receipts = [e for e in events_of(app_rt, APP, "EV-11") if "received_at" in e.payload]
    assert [e.payload["received_at"] for e in receipts] == [received.isoformat()]
    assert receipts[0].occurred_at == received
    (named,) = events_of(app_rt, APP, "notice_received:N-01")
    assert named.payload["received_at"] == received.isoformat()
```

To run the tests of this page, give the path `tests/notices/test_n01_n03.py` to the `test` command of `scripts/dev.py`.

## What the proof of concept does not do

The product does not print, mail or e-mail a notice. `send_notice` records that a user sent it, and a user records the receipt; the product does not check that the delivery happened. The template is demonstration text. Its review-rights wording does not independently establish whether FCA borrower rights apply to the particular recipient or request. No lawyer has compared the template with the model forms of Regulation B. The FCRA content of AR-17 is marked **[U]** in the specification, and the agency name of the ECOA notice is a working answer to question OI-13 that counsel must confirm. The 30 days of the review window come from the parameter `review_request_days`, not from the template text.

## Exercise

Open `src/los/notices/templates/N-01.txt.j2`. Delete the line "You have the right to appear in person before the credit review committee." and change the version line to `{# version: 2 #}`. Predict the result before you run the tests in `tests/notices/test_n01_n03.py`: `test_n01_has_every_required_content_item` fails at the assert for "appear in person before the credit review committee". The other tests of N-01 still pass, because they do not look for that line. Then put the line back.

For a second prediction, open `src/los/notices/render.py` and change `sorted(entries)` to `entries` in `_ranked_reasons`. The test `test_n01_reasons_print_in_rank_order` fails, because the fixture stores the reason of rank 2 first.
