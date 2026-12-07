# Review findings: workflow

The batch produced no draft. The local review checked the workflow against the specification.
Code references point to the source before this step (`6ce7569`).

### R1 Consummation without acceptance

- Kind: code
- Specification: WF-1 and §6.1 require “commitment accepted” before `closing_prep`.
- Code: `src/los/workflow/closing.py:90–98`, `consummate`: `if status not in ("approved", "closing_prep")` and `reason="closing started"`.
- Problem: A closer could record acceptance by starting closing. The applicant must accept first.
- Test: Call consummation for an approved application. Expect refusal and no EV-16.
- Confidence: high

### R2 Future consummation

- Kind: code
- Specification: EV-16, §6.2, is when the borrower “becomes contractually obligated”.
- Code: `src/los/workflow/closing.py:93–105`, `consummate`: `when = _at(rt, consummation_date)` and `occurred_at=when`.
- Problem: A future date could satisfy a wait on paper and create a loan now.
- Test: Try to consummate tomorrow. Expect refusal and no EV-16.
- Confidence: high

### R3 Missing waiting period events

- Kind: code
- Specification: DL-02 and DL-05, §7.2, require separate waits from the Loan Estimate and Closing Disclosure events.
- Code: `src/los/workflow/gates/g05_g07.py:229–238`, `consummation_gate`: `if earliest is not None and consummation_date < earliest:`.
- Problem: No trigger meant no date, so missing proof could let consummation pass.
- Test: Set AR-04 to covered without either event. Expect two blockers. Add EV-05 and expect only the DL-05 evidence blocker.
- Confidence: high

### R4 Flood insurance expired before release

- Kind: code
- Specification: G-06, §7.3, requires flood insurance “in force”.
- Code: `src/los/workflow/gates/g05_g07.py:255–270`, `_insurance_blockers`: `unmet = condition_blocker(rt, application_id, FLOOD_CONDITION)`.
- Problem: A past statement that insurance was in force did not prove cover on the release date.
- Test: Record the condition and add an expired flood policy. Expect refusal until a policy covers today.
- Confidence: high

### R5 Hazard insurance expired before release

- Kind: code
- Specification: G-06, §7.3, requires hazard insurance “in force”. §3.12 defines the first and last days of cover.
- Code: `src/los/workflow/gates/g05_g07.py:278–281`, `_insurance_blockers`: `fact_value(rt, "insurance_policy", p["id"], "coverage_type") == "hazard"`.
- Problem: An expired hazard policy could pass the gate.
- Test: Set expiry to yesterday and expect refusal. Set expiry to today and expect a pass.
- Confidence: high

### R6 Delegation does not cover the offer

- Kind: code
- Specification: IC-1, §10, requires authority valid “for the approver, exposure, risk rating and exception status”.
- Code: `src/los/workflow/decision.py:342–346`, `record_decision`: `overrides = {**approved, **counter} if state == "approved" else {}`.
- Problem: A user could offer more than the delegation permits.
- Test: Make a counteroffer above the user's limit when the original request is below it. Expect refusal and no EV-10.
- Confidence: high

### R7 Reduced approval has no active offer

- Kind: code
- Specification: WF-3, §6.1, says “Treat as CounterOffered unless the applicant requested the lower amount.”
- Code: `src/los/services/decision.py:206,242`, `send_notice_of_action` and `_counteroffer`: `decision.value == COUNTEROFFER`.
- Problem: A reduced approval in the counteroffer state neither started DL-10 at notice nor let the applicant accept it.
- Test: Send N-01 for a reduced approval with offer terms. Expect DL-10 to open and the offer to accept.
- Confidence: high

### R8 Offer accepted after expiry

- Kind: code
- Specification: 063 and §6.1 distinguish applicant acceptance from expiry. §3.11 stores `counteroffer_expires_at`.
- Code: `src/los/services/decision.py:260–280`, `accept_counteroffer`: `decision_id, offered = _counteroffer(rt, application_id)` followed by the term writes without an expiry check.
- Problem: A late acceptance could win when the daily job had not run.
- Test: Submit an acceptance on the day after expiry. Expect refusal and no acceptance event.
- Confidence: high

### R9 Fee with premature intent

- Kind: code
- Specification: 058, Part I C, puts intent to proceed “After receipt of Loan Estimate”.
- Code: `src/los/workflow/gates/g01_g04.py:88–103`, `fee_gate`: `if not _loan_estimate_received(rt, application_id)` and `if not events_of(rt, application_id, INTENT_TO_PROCEED)`.
- Problem: Intent from before receipt could permit a fee.
- Test: Record receipt one hour after intent on the same day. Expect G-01 to block the fee.
- Confidence: high

### R10 Verification check uses another application

- Kind: code
- Specification: G-02, §7.3, requires a Loan Estimate before requiring verification documents on a TRID loan.
- Code: `src/los/workflow/gates/g01_g04.py:114–122`, `verification_documents_gate`: `request_ids = [str(wanted)] if wanted else _request_ids(rt, application_id)`.
- Problem: An uncovered request from another case could make this check pass.
- Test: Use an uncovered request with a different application ID. Expect refusal.
- Confidence: high

### R11 Legal entity without signing evidence

- Kind: code
- Specification: G-05, §7.3, requires signing authority evidence. §3.1 uses `party_kind` to identify a legal entity.
- Code: `src/los/workflow/gates/g05_g07.py:171–175`, `_party_blockers`: `if not _present(entity_type) or entity_type == NOT_AN_ENTITY:`.
- Problem: The missing subtype hid a known legal entity.
- Test: Set the party kind to `legal_entity` without a subtype or evidence. Expect a signing blocker.
- Confidence: high

### R12 Changed executed terms evade reconciliation

- Kind: code
- Specification: IC-3, §10, requires approved, executed and booked terms to agree.
- Code: `src/los/workflow/gates/g05_g07.py:392`, `booking_gate`: `_terms_blockers(rt, [found[0]], "executed", "booked", "G07_TERMS_DIFFER", "G-07")`.
- Problem: A new executed term set after G-05 could differ from approval and still book.
- Test: Change the executed rate after funding. Book at the changed rate. Expect refusal.
- Confidence: high

### R13 Snapshot loses fact version identity

- Kind: code
- Specification: §3.13 calls for “the fact versions, determinations” at origination (103 and 197).
- Code: `src/los/workflow/closing.py:255–283`, `_snapshot_facts`: `{name: fact.value for name, fact in sorted(rt.store.current(entity, entity_id).items())}`. `_snapshot_determinations` omitted `determination_id`.
- Problem: Later readers could not identify the source version from the snapshot.
- Test: Book, change a fact, and read the original fact and determination IDs from the snapshot.
- Confidence: high

### R14 Delegation audit ignores the effective dates

- Kind: code
- Specification: IC-1, §10, requires a delegation valid “at the decision time”.
- Code: `src/los/workflow/decision.py:456–465`, `decisions_without_delegation`: `delegation["user_id"] in ("", user)` and the amount, rating and exception checks, with no date check.
- Problem: The audit accepted a linked row that took effect after the decision.
- Test: Move the linked row start after the decision. Expect the audit to list the decision.
- Confidence: high

### R15 Committee event omits deciding users

- Kind: code
- Specification: §3.11 requires “the ranked reasons for an upheld denial, and the deciding users” for DL-21 and N-09.
- Code: `src/los/services/review.py:207–209`, `committee_decision`: `payload={"upheld": upheld, "reasons": [item["code"] for item in ranked]}`.
- Problem: The payload did not contain the deciding users or explicit ranks.
- Test: Uphold a denial with two reasons. Expect both ranks and the deciding user in the event.
- Confidence: high

### R16 Two funding users versus a compensating control

- Kind: specification
- Specification: G-06 and §3.13 require different users. IC-2, §10, permits a compensating control for incompatible duties.
- Code: `src/los/workflow/gates/g05_g07.py:319–331`, `_duty_blockers`: `check_duty_pair(rt, application_id, pair, first_users, releaser)` for both funding pairs.
- Problem: The general control test and the disbursement-specific field constraint give different results.
- Test: File a compensating control and try release by the authorizer. Expect refusal under the stricter reading.
- Confidence: high

### R17 Decision gate applies approval conditions to denials

- Kind: specification
- Specification: G-03, §7.3, says “Credit decision” but includes conditions such as AR-15 within limit.
- Code: `src/los/workflow/gates/g01_g04.py:245–256`, `decision_gate`: `if context.get("decision") == "deny":` followed by `return result_of(blockers)`.
- Problem: If every condition applies to denial, an ineligible applicant cannot be denied for that very reason.
- Test: For an otherwise complete case that is over the lending limit, refuse approval but permit a denial by a user with proper authority.
- Confidence: high
